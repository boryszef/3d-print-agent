# Building models (`build_model` tool and `print-agent build`)

## Summary
A model is a build123d Python file inside the project, for example `models/bracket.py`, kept in
git. Claude builds it with the `build_model(path)` MCP tool, and the user builds it with
`print-agent build models/bracket.py`. Both run the file in a subprocess with a 60 s timeout and
write `build/models/bracket.stl`, mirroring the source path under a git-ignored `build/` folder.
When the model fails, the error output, including the traceback, comes back so it can be fixed.

## Model file convention
```python
"""Wall bracket for a 20 mm pipe."""      # what the part is for

from build123d import *

WIDTH = 30                                # parameters: UPPER_CASE constants, millimetres
THICKNESS = 3

...

result = ...                              # the finished part, exported to STL
```
- Units are millimetres.
- The file must assign the finished part to `result`.
- Parameters go at the top, so they're easy to tweak by hand.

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
  - The MCP tool returns the absolute STL path.
  - The CLI prints the path.
- **Errors**, which come back as a tool error or as CLI exit code 1 with the message:
  - a script exception, with its stderr and traceback;
  - a missing `result`;
  - a failed export;
  - a run longer than 60 s, after which the script is killed;
  - an invalid path.

## Out of scope (later slices, see roadmap.md)
- A geometry report.
- Rendered views.
- STEP export.
- Design checks.
- Parameter overrides.
