# print-agent requirements

## Summary
print-agent is a local MCP server that lets Claude Code design 3D-printable models with build123d.
Claude Code runs the conversation and calls the server's tools. That works on a Claude Pro plan,
with no API key and no API credits. The server currently has an `echo` smoke tool and
`build_model`, which builds a model file into an STL and reports its geometry, and
`render_model`, which also returns hidden-line views of the part as a PNG.

## Decisions
| Area | Decision |
|---|---|
| Architecture | An MCP server. The host (Claude Code) owns the conversation, the model and the context. No Claude API calls are made from this project. |
| SDK | `mcp` 2.x Python SDK, `MCPServer` (formerly FastMCP). |
| Transport | stdio, started with `print-agent serve`. Logs go to stderr, because stdout carries the protocol. |
| Host | Claude Code, registered through the project's `.mcp.json`. |
| Smoke tool | `echo(text)` returns `text` unchanged, to confirm the connection works. |
| Modelling tool | `build_model(path)` and `print-agent build FILE` build a model `.py` file in the project (it assigns `result`) in a subprocess (180 s timeout) and write `build/<path>.stl`. See [build_model.md](build_model.md). |
| Geometry report | Every build returns bbox, size, volume, solid count, validity and whether the part sits on z=0. Validity is `null` when the checks are skipped (`checks=false`, `--no-checks`). |
| Design guidance | Built into the server, not a separate skill: compact rules in the server instructions (always loaded) and the full guide (`src/print_agent/design_guide.md`) from the `design_guide` tool. |
| Design checks | Every build report carries `warnings` (overhang > 45°, walls < 1.2 mm, bed contact < 1 % of the footprint). They are advice: the STL is still written. A very detailed part can skip them, and the validity check, with `checks=false` (MCP) or `--no-checks` (CLI); `warnings` is then `null`. See [build_model.md](build_model.md). |
| Rendered views | `render_model` and `print-agent render FILE` draw iso, top, front and right hidden-line views (OCCT HLR, drawn with Pillow; no new dependencies) into one PNG. |

## Open items for later slices
See [roadmap.md](roadmap.md) for the full plan and order.

- STEP export.
