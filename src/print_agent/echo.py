"""Echo command: a smoke test that the Claude API is reachable."""

from anthropic import Anthropic
from loguru import logger

ECHO_SYSTEM_PROMPT = (
    "Reply with the user's message exactly as written. "
    "Do not add, remove or change anything, and do not add any commentary."
)
_MAX_TOKENS = 1024


class EchoRefusedError(RuntimeError):
    """Raised when Claude declines to answer the echo request."""


def echo(client: Anthropic, model: str, text: str) -> str:
    logger.info("Sending echo request to {}", model)
    response = client.messages.create(
        model=model,
        max_tokens=_MAX_TOKENS,
        system=ECHO_SYSTEM_PROMPT,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": text}],
    )
    logger.debug(
        "Echo response: model={}, stop_reason={}, usage={}",
        response.model,
        response.stop_reason,
        response.usage,
    )
    if response.stop_reason == "refusal":
        category = response.stop_details.category if response.stop_details else None
        raise EchoRefusedError(f"Claude refused the echo request (category: {category})")
    return "".join(block.text for block in response.content if block.type == "text")
