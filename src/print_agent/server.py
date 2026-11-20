"""MCP server exposing print-agent tools to the host (Claude Code)."""

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from print_agent.tools.build123d_runner import RunnerSettings, ScriptError, run_build123d

INSTRUCTIONS = (
    "Tools for designing 3D-printable models with build123d. "
    "Use build_model to turn build123d code into an STL file; units are millimetres."
)
_RUNNER_SETTINGS = RunnerSettings(output_dir=Path("output"), timeout_s=60)

server = MCPServer(name="print-agent", instructions=INSTRUCTIONS)


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged. Use it to check that the print-agent server is connected."""
    return text


@server.tool()
def build_model(code: str, name: str) -> str:
    """Run build123d code and export the part to output/<name>.stl.

    `code` is a Python script using build123d, in millimetres, that assigns the finished part
    to a variable named `result`. `name` may contain only letters, digits, '_' and '-'.
    Returns the absolute path of the STL file. If the script fails or runs longer than 60 s,
    the error output is returned instead, so the code can be fixed and retried.
    """
    # The SDK hides messages of other exceptions; these are meant for Claude to read.
    try:
        stl = run_build123d(code, name, _RUNNER_SETTINGS)
    except (ScriptError, ValueError) as error:
        raise ToolError(str(error)) from error
    return str(stl.resolve())
