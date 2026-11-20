# print-agent requirements

## Summary
print-agent is a local MCP server that lets Claude Code design 3D-printable models with build123d.
Claude Code runs the conversation and calls the server's tools. That works on a Claude Pro plan,
with no API key and no API credits. The current step provides a runnable stdio server with an
`echo` smoke tool. The build123d tool is the next feature.

## Decisions
| Area | Decision |
|---|---|
| Architecture | An MCP server. The host (Claude Code) owns the conversation, the model and the context. No Claude API calls are made from this project. |
| SDK | `mcp` 2.x Python SDK, `MCPServer` (formerly FastMCP). |
| Transport | stdio, started with `print-agent serve`. Logs go to stderr, because stdout carries the protocol. |
| Host | Claude Code, registered through the project's `.mcp.json`. |
| Smoke tool | `echo(text)` returns `text` unchanged, to confirm the connection works. |
| Modelling tool (next) | Claude writes a build123d Python script. The tool runs it in a subprocess with a timeout and exports STL/STEP. |

## Open items for the build123d tool
- Result contract: which errors, bounding box, volume and validity checks are returned.
- A PNG preview returned as an MCP image, so Claude can see the part.
- The subprocess timeout and the working directory.
- The output directory and file naming.
- Printability guidance in the server `instructions`: units in mm, minimum wall thickness, overhangs.
