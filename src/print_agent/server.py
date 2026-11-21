"""MCP server exposing print-agent tools to the host (Claude Code)."""

from pathlib import Path
from typing import TypedDict

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from print_agent.tools.build123d_runner import (
    DEFAULT_TIMEOUT_S,
    RunnerSettings,
    ScriptError,
    build_model_file,
)

INSTRUCTIONS = (
    "Tools for designing 3D-printable models with build123d. "
    "Models are .py files in the project; write or edit the file, then call build_model "
    "with its path to export build/<path>.stl. Units are millimetres. "
    "Check the returned geometry report against the design intent."
)


class GeometryReportDict(TypedDict):
    bbox_min: list[float]
    bbox_max: list[float]
    size: list[float]
    volume: float
    solids: int
    valid: bool
    on_build_plate: bool


class BuildModelResult(TypedDict):
    stl: str
    report: GeometryReportDict


server = MCPServer(name="print-agent", instructions=INSTRUCTIONS)


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged. Use it to check that the print-agent server is connected."""
    return text


@server.tool()
def build_model(path: str) -> BuildModelResult:
    """Build a model file and export the part to build/<path>.stl.

    Write the model file first, then pass its path relative to the project root
    (e.g. "models/bracket.py"). The file is a Python script using build123d, in millimetres:
    a docstring stating what the part is for, then as few independent parameters as possible
    (UPPER_CASE constants at the top). Derive every other dimension from them following the
    design intent, e.g. HOLE_DIAMETER = EDGE / 2 rather than a second parameter. Add a separate
    parameter only if the user wants it to vary independently or it is a fixed physical
    constraint (bolt size, fit tolerance). Assign the finished part to a variable named `result`.
    Returns the absolute STL path and a geometry report (mm): bbox_min, bbox_max, size, volume,
    solids, valid, on_build_plate. Check it: the size matches the intent, there is one valid
    solid, and on_build_plate is true (the part rests on z=0). If the model fails or runs
    longer than 60 s, the error output is returned instead, so the file can be fixed and rebuilt.
    """
    settings = RunnerSettings(project_root=Path.cwd(), timeout_s=DEFAULT_TIMEOUT_S)
    # The SDK hides messages of other exceptions; these are meant for Claude to read.
    try:
        built = build_model_file(Path(path), settings)
    except (ScriptError, ValueError) as error:
        raise ToolError(str(error)) from error
    report = built.report
    return {
        "stl": str(built.stl),
        "report": {
            "bbox_min": list(report.bbox_min),
            "bbox_max": list(report.bbox_max),
            "size": list(report.size),
            "volume": report.volume,
            "solids": report.solids,
            "valid": report.valid,
            "on_build_plate": report.on_build_plate,
        },
    }
