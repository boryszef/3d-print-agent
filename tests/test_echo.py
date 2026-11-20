from typing import Any

import pytest
from anthropic.types import Message
from click.testing import CliRunner

from print_agent import cli
from print_agent.config import DEFAULT_MODEL
from print_agent.echo import ECHO_SYSTEM_PROMPT, EchoRefusedError, echo


def _message(texts: list[str], stop_reason: str = "end_turn", **extra: Any) -> Message:
    return Message.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": DEFAULT_MODEL,
            "content": [{"type": "text", "text": t} for t in texts],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5},
            **extra,
        }
    )


class _FakeMessages:
    def __init__(self, reply: Message) -> None:
        self._reply = reply
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Message:
        self.calls.append(kwargs)
        return self._reply


class FakeClient:
    def __init__(self, reply: Message) -> None:
        self.messages = _FakeMessages(reply)


def test_echo_returns_reply_and_sends_request() -> None:
    client = FakeClient(_message(["hello, world!"]))

    result = echo(client, DEFAULT_MODEL, "hello, world!")  # type: ignore[arg-type]

    assert result == "hello, world!"
    (call,) = client.messages.calls
    assert call["model"] == DEFAULT_MODEL
    assert call["system"] == ECHO_SYSTEM_PROMPT
    assert call["messages"] == [{"role": "user", "content": "hello, world!"}]


def test_echo_joins_multiple_text_blocks() -> None:
    client = FakeClient(_message(["hello, ", "world!"]))

    result = echo(client, DEFAULT_MODEL, "hello, world!")  # type: ignore[arg-type]

    assert result == "hello, world!"


def test_echo_raises_on_refusal() -> None:
    reply = _message(
        [],
        stop_reason="refusal",
        stop_details={"type": "refusal", "category": "cyber", "explanation": None},
    )
    client = FakeClient(reply)

    with pytest.raises(EchoRefusedError, match="cyber"):
        echo(client, DEFAULT_MODEL, "something")  # type: ignore[arg-type]


def test_cli_echo_prints_reply(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "Anthropic", lambda: FakeClient(_message(["hello, world!"])))

    result = CliRunner().invoke(cli.main, ["echo", "hello, world!"])

    assert result.exit_code == 0
    assert result.stdout.strip() == "hello, world!"


def test_cli_echo_requires_text() -> None:
    result = CliRunner().invoke(cli.main, ["echo"])

    assert result.exit_code != 0
