# Building and rendering models (`build_model`, `render_model`, `print-agent build|render`)

## Summary
A model is a build123d Python file inside the project, for example `models/bracket.py`, kept in
git. Claude builds it with the `build_model(path)` MCP tool, and the user builds it with
`print-agent build models/bracket.py`. Both run the file in a subprocess with a 180 s timeout and
write `build/models/bracket.stl`, mirroring the source path under a git-ignored `build/` folder.
When the model fails, the error output, including the traceback, comes back so it can be fixed.
`render_model(path)` and `print-agent render` do the same build and also draw hidden-line views
of the part into `build/models/bracket.png`, so Claude can see it.

## Model file convention
```python
"""Cube with a through hole half the edge length."""   # what the part is for

from build123d import *

EDGE = 10                       # the only parameter, in millimetres
HOLE_DIAMETER = EDGE / 2        # derived from the design intent, not a parameter

result = Box(EDGE, EDGE, EDGE) - Cylinder(radius=HOLE_DIAMETER / 2, height=EDGE)
```
- Units are millimetres.
- The file must assign the finished part to `result`.
- Models are parametric, with as few independent parameters as possible. They go at the top,
  so they're easy to tweak by hand. Every other dimension is derived from them in code, so
  changing a parameter reshapes the whole part consistently.
- A value becomes its own parameter only if it should vary independently, or if it's a fixed
  physical constraint such as a bolt size or a fit tolerance.

## Behaviour
- **Input:** the path of a `.py` file, relative to the project root or absolute. It is rejected if:
  - it resolves to a place outside the project root;
  - it isn't a `.py` file;
  - it doesn't exist.
- **Project root:**
  - for the MCP tool, the server's working directory, which is the repo Claude Code runs in;
  - for the CLI, the current directory.
- **Execution:** a separate Python process runs the file with the server's environment, which has build123d installed. The working directory is the project root. Tracebacks point at the model file itself.
- **Output:** `build/<relative path>.stl`. Parent folders are created, and an existing file is overwritten.
  - `build/` ignores itself: the first build writes `build/.gitignore` containing `*`, so a fresh
    model repo needs no setup. An existing `build/.gitignore` is left alone.
  - The MCP tool returns `{"stl": "<absolute STL path>", "report": {...}}`.
  - The CLI prints the STL path on the first line, then the report in readable form.
- **Errors**, which come back as a tool error or as CLI exit code 1 with the message:
  - a script exception, with its stderr and traceback;
  - a missing `result`;
  - a failed export;
  - a run longer than 180 s, after which the script is killed;
  - an invalid path.

## Geometry report
Every successful build reports facts about `result`, a cheap first check against the design
intent. Lengths are in millimetres, rounded to 3 decimals.

| Field | Meaning |
|---|---|
| `bbox_min`, `bbox_max` | Bounding box corners, `[x, y, z]` |
| `size` | Bounding box size, `[x, y, z]` |
| `volume` | Volume in mm³ |
| `solids` | Number of solids; a printable part is normally 1 |
| `valid` | Whether the OCCT kernel considers the shape valid; `null` when checks are skipped |
| `on_build_plate` | Whether the lowest point is at z = 0 (within 1e-6 mm) |
| `warnings` | Design check findings, see below; empty when nothing was found, `null` when checks are skipped |

CLI form:
```
build/models/cube_with_hole.stl
size      10.000 × 10.000 × 10.000 mm
volume    785.130 mm³
solids    1 (valid)
on plate  no (min z = -5.000)
warnings  none
```

A `print()` in a model file goes to stderr, so it can't corrupt the report.

## Design checks
Every build, unless the checks are skipped (see below), checks the printability rules from the
design guide and reports what it finds as `warnings`. Each warning is `{"check": ..., "message": ..., "location": [x, y, z] | null}`; the
message is written for whoever fixes the model. Warnings are advice, not errors: the STL is still
written, because some findings are deliberate (for example a horizontal hole the guide says to
accept).

| Check | Flagged when |
|---|---|
| `overhang` | Faces above the part's lowest level face down more than 45° from vertical. A 45° chamfer passes. The message gives the overhanging area and its z range; the location is the centre of the largest such face. |
| `thin_wall` | A wall is thinner than 1.2 mm, measured from points inside each face along the inward normal to the opposite side. The message gives the thinnest wall; the location is where it was measured. |
| `bed_contact` | Flat faces at the part's lowest level cover less than 1 % of the footprint (bounding box X × Y): the part stands on an edge or a point. |

On a very detailed part, such as a wall with a brick texture of tens of thousands of faces, the
validity check and the design checks can run for many minutes. `checks=false` (MCP, on
`build_model` and `render_model`) or `--no-checks` (CLI) skips both: `valid` and `warnings` are
then `null`, and the CLI prints `validity not checked` and `warnings  not checked`.

The checks measure from the part's lowest point, so a part that isn't on the plate gets only
`on_build_plate: false`, not extra warnings.

The thresholds match the design guide. The CLI lists warnings one per line after the report:
```
warnings  thin_wall: wall 1.000 mm thick at (9.5, 0.0, 10.0), under the 1.2 mm minimum
```

## Rendered views
`render_model(path)` (MCP) and `print-agent render FILE` (CLI) build the model like `build_model`
and also write `build/<relative path>.png`: one 1600 × 1600 px image with four labelled panels in a
2 × 2 grid.

| Panel | Looking | Screen axes |
|---|---|---|
| iso | from (+1, −1, +1) towards the centre | Z up |
| top | down −Z | +X right, +Y up |
| front | along +Y (from −Y) | +X right, +Z up |
| right | along −X (from +X) | +Y right, +Z up |

- Grid layout: iso top-left, top top-right, front bottom-left, right bottom-right.
- The drawing is hidden-line, using OCCT's exact hidden-line removal:
  - visible edges are black;
  - hidden edges are light grey, so holes and internal features show through.
- All panels share one scale, centred on the bounding-box centre, so the views can be compared.
  A scale bar with a round length (for example "10 mm") is drawn in the corner.
- The MCP tool returns the PNG as an image, plus a short text with the STL and PNG paths.
  `build_model` stays text-only, because images are costly in context.
- The CLI prints the PNG path on the first line, then the geometry report.
- Errors are the same as for `build_model`.

## Out of scope (later slices, see roadmap.md)
- Shaded rendering, section views and custom view angles.
- Configurable check thresholds.
- STEP export.
- Design checks.
- Parameter overrides.
