"""MCP server exposing print-agent tools to the host (Claude Code)."""

from mcp.server.mcpserver import MCPServer

INSTRUCTIONS = "Tools for designing 3D-printable models with build123d."

server = MCPServer(name="print-agent", instructions=INSTRUCTIONS)


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged. Use it to check that the print-agent server is connected."""
    return text
