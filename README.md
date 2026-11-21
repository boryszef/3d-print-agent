# print-agent

print-agent is a local MCP server that lets Claude Code design 3D-printable models with
[build123d](https://github.com/gumyr/build123d). Claude Code runs the conversation, so a Claude Pro
plan is enough. You don't need an API key.

> Status: early. Tools: `echo` (connection check), `build_model` (model file → STL plus a geometry
> report) and `render_model` (the same, plus hidden-line views as a PNG). See
> [docs/requirements.md](docs/requirements.md) for the plan.

## Setup

```bash
uv sync
uv run pre-commit install
```

## Using it from Claude Code

The repo includes a `.mcp.json` that registers the server for this project. Start Claude Code in
the repo root. On first use it asks you to approve the `print-agent` server.

```bash
claude mcp list        # print-agent should show as connected
```

Then ask Claude something like: *"Make a 1×1×1 cm cube in models/cube.py"*. Claude writes the
file and builds it with `build_model`, and the STL lands in `build/models/cube.stl`.

## Model files

A model is a build123d Python file in your project, kept in git:

```python
"""Test cube for calibration."""

from build123d import *

SIZE = 10  # mm

result = Box(SIZE, SIZE, SIZE)
```

After editing it by hand, rebuild it yourself:

```bash
uv run print-agent build models/cube.py   # writes build/models/cube.stl, prints a geometry report
uv run print-agent render models/cube.py  # also draws iso/top/front/right views into build/models/cube.png
```

See [docs/build_model.md](docs/build_model.md) for the conventions and rules.

To run the server by hand, for example while debugging:

```bash
uv run print-agent -v serve   # speaks MCP on stdin/stdout, logs to stderr
```

## Development

```bash
uv run pytest
uv run pre-commit run --all-files   # ruff, ruff format, mypy, vulture
```

## Layout

```
.mcp.json                    # Claude Code project registration
src/print_agent/
  cli.py                     # click entry point (`serve`), logging setup
  server.py                  # MCPServer and its tools
  tools/build123d_runner.py  # builds model files in a subprocess
  tools/harness.py           # subprocess entry point: exports `result` to STL and reports its geometry
  tools/render.py            # hidden-line views of a part as a PNG grid
tests/
docs/requirements.md
```
