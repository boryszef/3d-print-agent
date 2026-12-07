"""MCP server exposing print-agent tools to the host (Claude Code)."""

import json
from importlib.resources import files
from pathlib import Path
from typing import TypedDict

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from print_agent.tools.build123d_runner import (
    DEFAULT_TIMEOUT_S,
    BuildResult,
    GeometryReport,
    RunnerSettings,
    ScriptError,
    build_model_file,
)

INSTRUCTIONS = (
    "Tools for designing 3D-printable models with build123d. Core rules:\n"
    "- Call design_guide before writing or substantially changing a model.\n"
    "- A model is a .py file in the project; assign the finished part to `result`.\n"
    "- Units are millimetres, Z is up, and the part rests on the build plate at z = 0.\n"
    "- Use as few independent parameters as possible; derive every other dimension.\n"
    "- Loop: build_model, check its geometry report and design warnings against the intent, "
    "then render_model to see the part; fix and repeat.\n"
    "- Printer, filament and slicing settings belong in the slicer, not in the model."
)

_DESIGN_GUIDE = files("print_agent").joinpath("design_guide.md").read_text(encoding="utf-8")


class DesignWarningDict(TypedDict):
    check: str
    message: str
    location: list[float] | None


class GeometryReportDict(TypedDict):
    bbox_min: list[float]
    bbox_max: list[float]
    size: list[float]
    volume: float
    solids: int
    valid: bool | None
    on_build_plate: bool
    warnings: list[DesignWarningDict] | None


class BuildModelResult(TypedDict):
    stl: str
    report: GeometryReportDict


server = MCPServer(name="print-agent", instructions=INSTRUCTIONS)


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged. Use it to check that the print-agent server is connected."""
    return text


@server.tool()
def design_guide() -> str:
    """Return the 3D-printing design guide (markdown).

    Read it before writing or substantially changing a model: workflow, model file
    convention, coordinates, printability rules, build123d idioms and an example model.
    """
    return _DESIGN_GUIDE


@server.tool()
def build_model(path: str, checks: bool = True) -> BuildModelResult:
    """Build a model file and export the part to build/<path>.stl.

    Write the model file first (see design_guide), then pass its path relative to the project
    root (e.g. "models/bracket.py"). The file is a build123d script in millimetres that assigns
    the finished part to `result`.
    Returns the absolute STL path and a geometry report (mm): bbox_min, bbox_max, size, volume,
    solids, valid, on_build_plate and warnings. Check it: the size matches the intent, there is
    one valid solid, and on_build_plate is true (the part rests on z=0). Warnings are design
    check findings (overhang, thin_wall, bed_contact): fix them, or tell the user why one is
    acceptable. checks=false skips the validity and design checks (valid and warnings are then
    null): use it only for a detailed part, such as a brick texture, whose checks run for
    minutes, and say that the part was not checked. If the model fails or runs
    longer than 180 s, the error output is returned instead, so the file can be fixed and rebuilt.
    """
    built = _build(path, render=False, checks=checks)
    return {"stl": str(built.stl), "report": _report_dict(built.report)}


@server.tool()
def render_model(path: str, checks: bool = True) -> list[Image | str]:
    """Build a model file like build_model and return hidden-line views of the part.

    Use it to see the part: after build_model's report looks right, or whenever shape,
    orientation or feature placement matters. Returns one PNG (also saved to build/<path>.png)
    with four panels sharing one scale: iso (top-left, seen from +X -Y +Z), top (top-right,
    +X right, +Y up), front (bottom-left, from -Y: +X right, +Z up), right (bottom-right,
    from +X: +Y right, +Z up). Black lines are visible edges, light grey lines hidden edges.
    A scale bar is in the bottom-right corner. The text part has the paths and the report.
    checks works as in build_model.
    """
    built = _build(path, render=True, checks=checks)
    assert built.png is not None
    summary = {
        "stl": str(built.stl),
        "png": str(built.png),
        "report": _report_dict(built.report),
    }
    return [Image(data=built.png.read_bytes(), format="png"), json.dumps(summary)]


def _build(path: str, render: bool, checks: bool) -> BuildResult:
    settings = RunnerSettings(project_root=Path.cwd(), timeout_s=DEFAULT_TIMEOUT_S)
    # The SDK hides messages of other exceptions; these are meant for Claude to read.
    try:
        return build_model_file(Path(path), settings, render=render, checks=checks)
    except (ScriptError, ValueError) as error:
        raise ToolError(str(error)) from error


def _report_dict(report: GeometryReport) -> GeometryReportDict:
    return {
        "bbox_min": list(report.bbox_min),
        "bbox_max": list(report.bbox_max),
        "size": list(report.size),
        "volume": report.volume,
        "solids": report.solids,
        "valid": report.valid,
        "on_build_plate": report.on_build_plate,
        "warnings": None
        if report.warnings is None
        else [
            {
                "check": warning.check,
                "message": warning.message,
                "location": None if warning.location is None else list(warning.location),
            }
            for warning in report.warnings
        ],
    }
