# print-agent

print-agent is a local MCP server that lets Claude Code design 3D-printable models with
[build123d](https://github.com/gumyr/build123d). See [Examples](#examples) for models made this way.

> Tools: `echo` (connection check), `design_guide` (3D-printing guidance),
> `build_model` (model file → STL plus a geometry report with design warnings) and `render_model`
> (the same, plus hidden-line views as a PNG). See [docs/requirements.md](docs/requirements.md) and
> [docs/roadmap.md](docs/roadmap.md) for the plan.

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

Then ask Claude something like: *"Make a 1×1×1 cm cube in models/cube.py"*. Claude reads the
design guide (`design_guide`), writes the file, builds it with `build_model`, checks it with
`render_model`, and the STL lands in `build/models/cube.stl`. The 3D-printing guidance is built
into the server, so there is no separate skill to install.

A drawing often says more than a description. Sketch the part by hand, or make a technical
drawing with the key dimensions, then scan or photograph it. Paste the image into Claude Code, drag
the file in, or give its path, for example: *"Model the bracket in @sketches/bracket.jpg as
models/bracket.py"*. Claude reads the drawing, asks about anything unclear, and compares its
rendered views with your sketch.

## Enabling and disabling the server in Claude Code

The server treats the directory Claude Code runs in as the project, so models are read from and
built into the repo you are working in.

### Install the command

Install it once, from this checkout. It gets its own environment with build123d, and `--editable`
makes it follow the code here:

```bash
uv tool install --editable /path/to/print-agent
uv tool install --editable --reinstall /path/to/print-agent   # after dependency changes
uv tool uninstall print-agent                                 # to remove it
```

### Register the server

To register it for all your repos:

```bash
claude mcp add --scope user print-agent -- print-agent serve
```

Use `--scope local` instead to enable it only for the repo you're in.

In this repo, `.mcp.json` also registers the server for development, running it with `uv run` from
the live checkout. Claude Code asks you to approve it on first start. A project-scoped server takes
precedence over a user-scoped one with the same name.

### Check it

```bash
claude mcp list            # print-agent should show as connected
```

### Disable it for a while

Inside Claude Code, run `/mcp`, select `print-agent`, and choose disable. Choose enable to turn it
back on.

### Remove it

```bash
claude mcp remove print-agent --scope user    # the user-wide registration
claude mcp reset-project-choices              # forget your approval of this repo's .mcp.json
```

Restart Claude Code after adding or removing the server, or after changing its tools.

## Model repos

Any git repo works as a model repo: put model files in `models/`, ask Claude for a model, and
rebuild by hand with `print-agent build models/<name>.py`. `build/` ignores itself (it contains
its own `.gitignore`), so there is nothing to set up.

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
print-agent build models/cube.py   # writes build/models/cube.stl, prints a geometry report
print-agent render models/cube.py  # also draws iso/top/front/right views into build/models/cube.png
print-agent build --no-checks models/wall.py  # skips the slow validity and design checks
```

A build times out after 180 s. On a very detailed part, such as a brick texture, the validity and
design checks alone can take minutes; `--no-checks` skips them.

See [docs/build_model.md](docs/build_model.md) for the conventions and rules, and
[examples/](examples) for complete models that follow them.

To run the server by hand, for example while debugging:

```bash
uv run print-agent -v serve   # speaks MCP on stdin/stdout, logs to stderr
```

## Examples

[examples/](examples) holds finished models, each with its source, rendered views and STL:

- Bottle mount ([source](examples/bottle_mount.py), [STL](examples/bottle_mount.stl)): a holder
  for a pet drinking bottle, clamped to a square-mesh cage with two M5 screws. It prints
  as two parts.

  ![Bottle mount](examples/bottle_mount.png)

- Paint stand ([source](examples/paint_stand.py), [STL](examples/paint_stand.stl)): a round
  two-tier stand for 19 Vallejo dropper bottles. Trays stack, and M6 threaded rods through the
  upper tier can hold a stack together.

  ![Paint stand](examples/paint_stand.png)

Rebuild one with `print-agent render examples/<name>.py`. The output lands in `build/examples/`.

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
  design_guide.md            # 3D-printing guidance served by the design_guide tool
  tools/build123d_runner.py  # builds model files in a subprocess
  tools/harness.py           # subprocess entry point: exports `result` to STL and reports its geometry
  tools/checks.py            # design checks (overhangs, thin walls, bed contact) for the build report
  tools/render.py            # hidden-line views of a part as a PNG grid
tests/
examples/                    # finished models with their rendered views and STLs
docs/build_model.md          # model file conventions and design checks
docs/requirements.md
docs/roadmap.md
```
