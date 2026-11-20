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
