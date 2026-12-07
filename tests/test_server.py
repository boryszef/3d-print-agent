from pathlib import Path
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ImageContent, TextContent

from print_agent.server import INSTRUCTIONS, server

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def _call(name: str, arguments: dict[str, Any]) -> CallToolResult:
    result = await server.call_tool(name, arguments)
    assert isinstance(result, CallToolResult)
    return result


async def test_echo_tool_is_listed() -> None:
    tools = await server.list_tools()

    assert "echo" in {tool.name for tool in tools}


async def test_echo_returns_text_unchanged() -> None:
    result = await _call("echo", {"text": "hello, world!"})

    assert result.structured_content == {"result": "hello, world!"}


async def test_echo_accepts_empty_text() -> None:
    result = await _call("echo", {"text": ""})

    assert result.structured_content == {"result": ""}


async def test_echo_requires_text() -> None:
    with pytest.raises(ToolError):
        await server.call_tool("echo", {})


CUBE_CODE = "from build123d import Box\nresult = Box(10, 10, 10)\n"


async def test_build_model_tool_is_listed() -> None:
    tools = await server.list_tools()

    assert "build_model" in {tool.name for tool in tools}


async def test_build_model_builds_model_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "cube.py").write_text(CUBE_CODE)

    result = await _call("build_model", {"path": "models/cube.py"})

    stl = tmp_path / "build" / "models" / "cube.stl"
    content = result.structured_content
    assert content is not None
    assert content["stl"] == str(stl)
    assert content["report"]["size"] == pytest.approx([10, 10, 10])
    assert content["report"]["solids"] == 1
    assert content["report"]["warnings"] == []
    assert stl.stat().st_size > 0


async def test_build_model_reports_script_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "broken.py").write_text("1 / 0\n")

    with pytest.raises(ToolError, match="ZeroDivisionError"):
        await server.call_tool("build_model", {"path": "broken.py"})


async def test_build_model_rejects_path_outside_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (tmp_path / "outside.py").write_text(CUBE_CODE)
    monkeypatch.chdir(project)

    with pytest.raises(ToolError, match="outside the project"):
        await server.call_tool("build_model", {"path": "../outside.py"})


async def test_render_model_tool_is_listed() -> None:
    tools = await server.list_tools()

    assert "render_model" in {tool.name for tool in tools}


async def test_render_model_returns_png_image_and_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "cube.py").write_text(CUBE_CODE)

    result = await _call("render_model", {"path": "models/cube.py"})

    png = tmp_path / "build" / "models" / "cube.png"
    images = [item for item in result.content if isinstance(item, ImageContent)]
    texts = [item.text for item in result.content if isinstance(item, TextContent)]
    assert len(images) == 1
    assert images[0].mime_type == "image/png"
    assert any(str(png) in text for text in texts)
    assert png.stat().st_size > 0


async def test_render_model_reports_script_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "broken.py").write_text("1 / 0\n")

    with pytest.raises(ToolError, match="ZeroDivisionError"):
        await server.call_tool("render_model", {"path": "broken.py"})


async def test_design_guide_returns_the_guide() -> None:
    result = await _call("design_guide", {})

    assert result.structured_content is not None
    guide = result.structured_content["result"]
    assert guide.startswith("# Designing 3D-printable models")
    assert "## Printability" in guide


def test_instructions_carry_the_core_rules() -> None:
    for phrase in ("design_guide", "z = 0", "render_model", "result", "slicer"):
        assert phrase in INSTRUCTIONS


async def test_build_model_without_checks_returns_null_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "cube.py").write_text(CUBE_CODE)

    result = await _call("build_model", {"path": "cube.py", "checks": False})

    assert result.structured_content is not None
    report = result.structured_content["report"]
    assert report["valid"] is None
    assert report["warnings"] is None
