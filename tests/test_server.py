from pathlib import Path
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult

from print_agent.server import server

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
