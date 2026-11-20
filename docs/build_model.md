# `build_model` tool requirements

## Summary
`build_model(code, name)` is the first build123d tool. Claude passes build123d Python code that
assigns the finished part to `result`. The tool runs the code in a subprocess with a timeout and
writes `output/<name>.stl`. If the script fails or times out, the tool fails with the script's
error output so Claude can fix the code. This is the smallest slice that lets Claude Code produce a
printable 1×1×1 cm cube.

## Behaviour
- **Inputs:**
  - `code`: build123d Python source. Units are millimetres. It must assign the part to `result`.
  - `name`: the output file name without extension. Only letters, digits, `_` and `-` are allowed. Anything else is rejected, which blocks path traversal.
- **Execution:** the code runs in a separate Python process with the server's environment, which has build123d installed. A small harness loads the script, takes `result` and exports it with `build123d.export_stl`.
- **Output:** `output/<name>.stl`, relative to the server's working directory (the repo root when launched from `.mcp.json`). An existing file with the same name is overwritten. The tool returns the absolute path.
- **Errors:** each of these makes the tool fail with a message Claude sees:
  - a script exception, reported with the script's stderr including the traceback;
  - a missing `result`;
  - a failed export;
  - a run longer than 60 s, after which the script is killed.

## Out of scope (later slices)
- Bounding box, volume and validity stats.
- A PNG preview.
- STEP export.
- Printability guidance and checks.
- Sandboxing beyond a separate process. Claude Code already asks before each tool call.
