"""Printability checks on a built part; the thresholds match design_guide.md.

See the "Design checks" section of docs/build_model.md.
"""

import math
from typing import Any

from build123d import Face, GeomType, Shape, Vector
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector

MIN_WALL_MM = 1.2
MAX_OVERHANG_DEG = 45.0
MIN_BED_CONTACT = 0.01  # fraction of the bounding-box footprint

_MAX_RAYS = 1000
_MAX_GRID = 5  # samples per face side, at most
_NORMAL_EPS = 1e-3  # lets an exact 45° chamfer pass
_LEVEL_TOL_MM = 1e-3

Warning = dict[str, Any]


def design_warnings(part: Shape[Any]) -> list[Warning]:
    faces = list(part.faces())
    lowest = part.bounding_box().min.Z
    grid = max(1, min(_MAX_GRID, math.isqrt(_MAX_RAYS // max(len(faces), 1))))
    found = [
        _overhang(faces, lowest, grid),
        _thin_wall(part, faces, grid),
        _bed_contact(part, faces, lowest),
    ]
    return [warning for warning in found if warning is not None]


def _overhang(faces: list[Face], lowest: float, grid: int) -> Warning | None:
    limit = -math.sin(math.radians(90 - MAX_OVERHANG_DEG)) - _NORMAL_EPS
    overhanging: list[tuple[float, Face]] = []
    for face in faces:
        if face.geom_type == GeomType.PLANE:
            down = 1.0 if limit > face.normal_at().Z else 0.0
        else:
            samples = _samples(face, grid)
            hits = [p for p, n in samples if limit > n.Z and lowest + _LEVEL_TOL_MM < p.Z]
            down = len(hits) / len(samples) if samples else 0.0
        if down and lowest + _LEVEL_TOL_MM < face.bounding_box().max.Z:
            overhanging.append((face.area * down, face))
    if not overhanging:
        return None
    area = sum(a for a, _ in overhanging)
    z_low = min(f.bounding_box().min.Z for _, f in overhanging)
    z_high = max(f.bounding_box().max.Z for _, f in overhanging)
    largest = max(overhanging, key=lambda item: item[0])[1]
    where = (
        f"at z = {z_low:.1f} mm"
        if round(z_low, 1) == round(z_high, 1)
        else f"between z = {z_low:.1f} and {z_high:.1f} mm"
    )
    return {
        "check": "overhang",
        "message": (
            f"{area:.1f} mm² of faces lean more than {MAX_OVERHANG_DEG:g}° from vertical, "
            f"{where}; they need support, a short bridge or a 45° chamfer"
        ),
        "location": _xyz(largest.center()),
    }


def _thin_wall(part: Shape[Any], faces: list[Face], grid: int) -> Warning | None:
    # One intersector for all rays: OCCT prepares the part once and skips faces by their
    # bounding boxes, about 15 times faster than Shape.find_intersection_points per ray.
    rays = IntCurvesFace_ShapeIntersector()
    rays.Load(part.wrapped, _LEVEL_TOL_MM / 1000)
    thinnest: tuple[float, Vector] | None = None
    for face in faces:
        for point, normal in _samples(face, grid):
            inward = -normal
            line = gp_Lin(gp_Pnt(point.X, point.Y, point.Z), gp_Dir(inward.X, inward.Y, inward.Z))
            # hits from just past the start point onwards; the parameter is the distance
            rays.Perform(line, _LEVEL_TOL_MM, math.inf)
            ahead = [rays.WParameter(i) for i in range(1, rays.NbPnt() + 1)]
            if ahead and (thinnest is None or min(ahead) < thinnest[0]):
                thinnest = (min(ahead), point)
    if thinnest is None or thinnest[0] >= MIN_WALL_MM - _LEVEL_TOL_MM:
        return None
    thickness, point = thinnest
    x, y, z = _xyz(point)
    return {
        "check": "thin_wall",
        "message": (
            f"wall {thickness:.3f} mm thick at ({x:.1f}, {y:.1f}, {z:.1f}), "
            f"under the {MIN_WALL_MM:g} mm minimum"
        ),
        "location": [x, y, z],
    }


def _bed_contact(part: Shape[Any], faces: list[Face], lowest: float) -> Warning | None:
    size = part.bounding_box().size
    footprint = size.X * size.Y
    contact = sum(
        face.area
        for face in faces
        if face.geom_type == GeomType.PLANE
        and face.normal_at().Z < -1 + _NORMAL_EPS
        and abs(face.center().Z - lowest) <= _LEVEL_TOL_MM
    )
    if footprint <= 0 or contact >= MIN_BED_CONTACT * footprint:
        return None
    return {
        "check": "bed_contact",
        "message": (
            f"only {contact:.1f} mm² of flat face on the bed (footprint {footprint:.1f} mm²); "
            f"the part stands on an edge or a point"
        ),
        "location": None,
    }


def _samples(face: Face, grid: int) -> list[tuple[Vector, Vector]]:
    """Points inside the face, away from its edges, with the outward normal at each."""
    steps = [0.5] if grid == 1 else [0.2 + 0.6 * i / (grid - 1) for i in range(grid)]
    samples = []
    for u in steps:
        for v in steps:
            point = face.position_at(u, v)
            if face.is_inside(point):
                samples.append((point, face.normal_at(point)))
    return samples


def _xyz(vector: Vector) -> list[float]:
    return [round(vector.X, 3) + 0.0, round(vector.Y, 3) + 0.0, round(vector.Z, 3) + 0.0]
