# print-agent

print-agent is a local MCP server that lets Claude Code design 3D-printable models with
[build123d](https://github.com/gumyr/build123d). Claude Code runs the conversation, so a Claude Pro
plan is enough. You don't need an API key.

> Status: early. Tools: `echo` (connection check) and `build_model` (build123d code → STL). See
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

Then ask Claude something like: *"Make a 1×1×1 cm cube called cube"*. The STL lands in
`output/cube.stl`.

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
  tools/build123d_runner.py  # runs build123d scripts in a subprocess
  tools/harness.py           # subprocess entry point: exports `result` to STL
tests/
docs/requirements.md
```
