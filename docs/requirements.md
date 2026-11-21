# print-agent requirements

## Summary
print-agent is a local MCP server that lets Claude Code design 3D-printable models with build123d.
Claude Code runs the conversation and calls the server's tools. That works on a Claude Pro plan,
with no API key and no API credits. The server currently has an `echo` smoke tool and
`build_model`, which builds a model file into an STL and reports its geometry.

## Decisions
| Area | Decision |
|---|---|
| Architecture | An MCP server. The host (Claude Code) owns the conversation, the model and the context. No Claude API calls are made from this project. |
| SDK | `mcp` 2.x Python SDK, `MCPServer` (formerly FastMCP). |
| Transport | stdio, started with `print-agent serve`. Logs go to stderr, because stdout carries the protocol. |
| Host | Claude Code, registered through the project's `.mcp.json`. |
| Smoke tool | `echo(text)` returns `text` unchanged, to confirm the connection works. |
| Modelling tool | `build_model(path)` and `print-agent build FILE` build a model `.py` file in the project (it assigns `result`) in a subprocess (60 s timeout) and write `build/<path>.stl`. See [build_model.md](build_model.md). |
| Geometry report | Every build returns bbox, size, volume, solid count, validity and whether the part sits on z=0. |

## Open items for later slices
See [roadmap.md](roadmap.md) for the full plan and order.

- A PNG preview returned as an MCP image, so Claude can see the part.
- STEP export.
- Printability guidance (units in mm, minimum wall thickness, overhangs), planned as a skill.
