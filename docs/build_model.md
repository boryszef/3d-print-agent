# Building models (`build_model` tool and `print-agent build`)

## Summary
A model is a build123d Python file inside the project, for example `models/bracket.py`, kept in
git. Claude builds it with the `build_model(path)` MCP tool, and the user builds it with
`print-agent build models/bracket.py`. Both run the file in a subprocess with a 60 s timeout and
write `build/models/bracket.stl`, mirroring the source path under a git-ignored `build/` folder.
When the model fails, the error output, including the traceback, comes back so it can be fixed.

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
  - The MCP tool returns `{"stl": "<absolute STL path>", "report": {...}}`.
  - The CLI prints the STL path on the first line, then the report in readable form.
- **Errors**, which come back as a tool error or as CLI exit code 1 with the message:
  - a script exception, with its stderr and traceback;
  - a missing `result`;
  - a failed export;
  - a run longer than 60 s, after which the script is killed;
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
| `valid` | Whether the OCCT kernel considers the shape valid |
| `on_build_plate` | Whether the lowest point is at z = 0 (within 1e-6 mm) |

The report gives facts only. Design checks (overhangs, thin walls) come later.

CLI form:
```
build/models/cube_with_hole.stl
size      10.000 × 10.000 × 10.000 mm
volume    785.130 mm³
solids    1 (valid)
on plate  no (min z = -5.000)
```

A `print()` in a model file goes to stderr, so it can't corrupt the report.

## Out of scope (later slices, see roadmap.md)
- Rendered views.
- STEP export.
- Design checks.
- Parameter overrides.
