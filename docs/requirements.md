# print-agent requirements

## Summary
print-agent is a local MCP server that lets Claude Code design 3D-printable models with build123d.
Claude Code runs the conversation and calls the server's tools. That works on a Claude Pro plan,
with no API key and no API credits. The server currently has an `echo` smoke tool and
`build_model`, which turns build123d code into an STL file.

## Decisions
| Area | Decision |
|---|---|
| Architecture | An MCP server. The host (Claude Code) owns the conversation, the model and the context. No Claude API calls are made from this project. |
| SDK | `mcp` 2.x Python SDK, `MCPServer` (formerly FastMCP). |
| Transport | stdio, started with `print-agent serve`. Logs go to stderr, because stdout carries the protocol. |
| Host | Claude Code, registered through the project's `.mcp.json`. |
| Smoke tool | `echo(text)` returns `text` unchanged, to confirm the connection works. |
| Modelling tool | `build_model(code, name)`: Claude writes build123d code that assigns `result`. The tool runs it in a subprocess (60 s timeout) and writes `output/<name>.stl`. See [build_model.md](build_model.md). |

## Open items for later slices
See [roadmap.md](roadmap.md) for the full plan and order.

- Geometry stats in the result: bounding box, volume, validity.
- A PNG preview returned as an MCP image, so Claude can see the part.
- STEP export.
- Printability guidance (units in mm, minimum wall thickness, overhangs), planned as a skill.
