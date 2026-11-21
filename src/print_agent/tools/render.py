"""Hidden-line views of a part, drawn into one PNG grid. See docs/build_model.md."""

import math
from dataclasses import dataclass
from typing import Any

from build123d import Edge, GeomType, Shape, Vector
from PIL import Image, ImageDraw, ImageFont

Point = tuple[float, float]
Polyline = list[Point]


@dataclass(frozen=True)
class _View:
    name: str
    direction: tuple[float, float, float]  # from the part centre towards the camera
    up: tuple[float, float, float]
    cell: tuple[int, int]  # (column, row) in the grid


_VIEWS = (
    _View("iso", (1, -1, 1), (0, 0, 1), (0, 0)),
    _View("top", (0, 0, 1), (0, 1, 0), (1, 0)),
    _View("front", (0, -1, 0), (0, 0, 1), (0, 1)),
    _View("right", (1, 0, 0), (0, 0, 1), (1, 1)),
)
# Sizes in pixels at the reference panel size; they scale with the actual panel size.
_REFERENCE_PANEL_PX = 400
_MARGIN_PX = 48  # labels and the scale bar live in this border
_FONT_PX = 16
_CURVE_STEPS = 48
_VISIBLE = (0, 0, 0)
_HIDDEN = (190, 190, 190)
_BACKGROUND = (255, 255, 255)
_GRID_LINE = (225, 225, 225)


def render_views(part: Shape[Any], panel_px: int = 800) -> Image.Image:
    """Draw the iso, top, front and right views of `part` as a 2 × 2 grid."""
    box = part.bounding_box()
    centre = box.center()
    distance = 3 * max(box.diagonal, 1.0)
    projected = {view.name: _project(part, view, centre, distance) for view in _VIEWS}

    # One scale for all panels, so the views can be compared. Projections are centred on 0.
    extent = max(
        (
            abs(c)
            for visible, hidden in projected.values()
            for line in visible + hidden
            for point in line
            for c in point
        ),
        default=1.0,
    )
    k = panel_px / _REFERENCE_PANEL_PX
    scale = (panel_px / 2 - _MARGIN_PX * k) / max(extent, 1e-9)

    image = Image.new("RGB", (2 * panel_px, 2 * panel_px), _BACKGROUND)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=round(_FONT_PX * k))
    for view in _VIEWS:
        left, top = view.cell[0] * panel_px, view.cell[1] * panel_px
        cx, cy = left + panel_px / 2, top + panel_px / 2

        def to_px(point: Point, cx: float = cx, cy: float = cy) -> Point:
            return (cx + point[0] * scale, cy - point[1] * scale)

        visible, hidden = projected[view.name]
        for line in hidden:
            draw.line([to_px(p) for p in line], fill=_HIDDEN, width=round(k))
        for line in visible:
            draw.line([to_px(p) for p in line], fill=_VISIBLE, width=round(2 * k))
        draw.text((left + 10 * k, top + 10 * k), view.name, fill=_VISIBLE, font=font)

    draw.line([(panel_px, 0), (panel_px, 2 * panel_px)], fill=_GRID_LINE, width=1)
    draw.line([(0, panel_px), (2 * panel_px, panel_px)], fill=_GRID_LINE, width=1)
    _draw_scale_bar(draw, font, scale, max(box.size.X, box.size.Y, box.size.Z), 2 * panel_px, k)
    return image


def _project(
    part: Shape[Any], view: _View, centre: Vector, distance: float
) -> tuple[list[Polyline], list[Polyline]]:
    origin = centre + Vector(*view.direction).normalized() * distance
    visible, hidden = part.project_to_viewport(origin, viewport_up=view.up, look_at=centre)
    return [_polyline(edge) for edge in visible], [_polyline(edge) for edge in hidden]


def _polyline(edge: Edge) -> Polyline:
    steps = 1 if edge.geom_type == GeomType.LINE else _CURVE_STEPS
    points = (edge.position_at(i / steps) for i in range(steps + 1))
    return [(point.X, point.Y) for point in points]


def _draw_scale_bar(
    draw: ImageDraw.ImageDraw,
    font: Any,
    scale: float,
    part_size: float,
    image_px: int,
    k: float,
) -> None:
    length = _round_length(part_size / 4)
    bar_px = length * scale
    right, y = image_px - 16 * k, image_px - 20 * k
    draw.line([(right - bar_px, y), (right, y)], fill=_VISIBLE, width=round(3 * k))
    for x in (right - bar_px, right):
        draw.line([(x, y - 5 * k), (x, y + 5 * k)], fill=_VISIBLE, width=round(2 * k))
    label = f"{length:g} mm"
    draw.text((right - bar_px - 8 * k, y), label, fill=_VISIBLE, font=font, anchor="rm")


def _round_length(target: float) -> float:
    """The largest 1, 2 or 5 × 10^k not above `target`."""
    if target <= 0:
        return 1.0
    power = 10.0 ** math.floor(math.log10(target))
    return max(step * power for step in (1, 2, 5) if step * power <= target)
