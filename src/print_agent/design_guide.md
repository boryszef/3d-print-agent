# Designing 3D-printable models with print-agent

Typical values below assume FDM printing with a 0.4 mm nozzle. They are design guidance, not
printer settings: printer, filament and slicing settings (supports, infill, layer height) belong
in the slicer, never in the model.

## Workflow
1. Write or edit the model file, a `.py` file in the project (e.g. `models/bracket.py`).
2. Call `build_model` with its path. Check the geometry report against the design intent:
   - `size` matches the requested dimensions;
   - `solids` is 1 and `valid` is true;
   - `on_build_plate` is true;
   - `warnings` lists design check findings (overhang, thin wall, poor bed contact) against the
     rules below. Fix each one, or tell the user why it's acceptable (for example a horizontal
     clearance hole).
3. Call `render_model` to see the part whenever shape, orientation or feature placement matters.
   Black lines are visible edges, grey lines hidden ones.
4. Fix and repeat. The user may also edit the file by hand and rebuild with `print-agent build`;
   read the file again before changing it.
5. A very detailed part, such as a surface texture with tens of thousands of faces, can take
   minutes to check. Build it with `checks=false` only then: `valid` and `warnings` come back
   `null`, so tell the user the part was not checked.

## Model file convention
- A docstring stating what the part is for.
- As few independent parameters as possible: UPPER_CASE constants at the top, in millimetres.
- Every other dimension is derived from them, following the design intent:
  `HOLE_DIAMETER = EDGE / 2`, not a second parameter.
- A value becomes its own parameter only if the user wants it to vary independently, or if it's
  a fixed physical constraint such as a bolt size or a fit tolerance.
- The finished part is assigned to `result`.

## Coordinates
- Units are millimetres; Z is up.
- The part rests on the build plate: its lowest point is at z = 0, with its largest flat face
  down. Centre it in X and Y.
- Use `align=(Align.CENTER, Align.CENTER, Align.MIN)` on the base solid. Place other features
  relative to it with `Pos(x, y, z)`; build123d primitives are centred on the origin by default.

## Printability
- **Walls:** at least 1.2 mm thick. Details such as ribs, pins and embossed text: at least 0.8 mm.
- **Overhangs:** faces leaning out more than 45° from vertical need support. Prefer 45° chamfers
  under overhanging features.
- **Bridges:** horizontal spans between two supports print well when short (roughly up to 10 mm).
- **Horizontal holes:** the top of the hole sags. Use a teardrop profile for precise holes, or
  accept the sag for clearance holes.
- **Bottom edges:** chamfer them rather than filleting; a fillet on a bottom edge is an overhang.
  A small bottom chamfer (0.3–0.5 mm) also hides the first-layer squish ("elephant foot").
  Fillets are fine on top and vertical edges.
- **Fits and tolerances:** printed holes come out small and pegs come out large. Keep tolerances
  as named constants:
  - clearance hole for a bolt: nominal diameter + 0.2–0.4 mm;
  - sliding fit between mating parts: about 0.3 mm gap per side;
  - press fit: 0–0.1 mm.
- **Orientation:** layer bonds are the weakest direction. Orient the part so loads run along the
  layers rather than pulling them apart, and so overhangs and supports are minimal.

## build123d idioms
- Algebra mode: combine solids with `+` (union), `-` (cut) and `&` (intersection). Place them
  with `Pos(x, y, z) * shape` and `Rot(x_deg, y_deg, z_deg) * shape`.
- Primitives: `Box`, `Cylinder`, `Sphere`, `Cone`, `Torus`. For profiles, sketch in 2D
  (`Rectangle`, `Circle`, `Polygon`) and `extrude(sketch, amount=...)`.
- Selecting edges and faces:
  - `part.edges().filter_by(Axis.Z)` gives the vertical edges;
  - `part.edges().group_by(Axis.Z)[0]` gives the bottom edges, and `[-1]` the top edges;
  - `part.faces().sort_by(Axis.Z)[-1]` gives the top face.
- Rounding and bevels: `fillet(edges, radius=...)` and `chamfer(edges, length=...)`. Apply them
  after the booleans, to the final shape.

## Example
A cube with a through hole half the edge length, resting on the plate, with all edges chamfered
by 5 % of the edge:

```python
"""Cube with a through hole half the edge length, all edges chamfered."""

from build123d import Align, Box, Cylinder, Pos, chamfer

EDGE = 10  # mm, the only parameter

HOLE_DIAMETER = EDGE / 2
CHAMFER = 0.05 * EDGE

body = Box(EDGE, EDGE, EDGE, align=(Align.CENTER, Align.CENTER, Align.MIN))
hole = Pos(0, 0, EDGE / 2) * Cylinder(radius=HOLE_DIAMETER / 2, height=2 * EDGE)
result = chamfer((body - hole).edges(), length=CHAMFER)
```
