# `print-agent echo` requirements

## Summary
`print-agent echo TEXT` sends TEXT to Claude, which repeats it back word for word, and prints the
reply. It is a smoke test that confirms credentials, the model ID and the SDK work, ahead of the
interactive chat. Tests use a fake client only. A refusal is reported as an error, and there is no
model fallback.

## Behaviour
- Usage is `print-agent echo TEXT [--model M]`. TEXT is required. `--model` defaults to `claude-opus-5-5`.
- The command makes one Messages API call (`client.messages.create`):
  - the system prompt tells Claude to reply with the user's message exactly, with nothing added;
  - `output_config.effort` is `low`, because thinking can't be disabled on Opus 5.5 and low effort is the cheapest setting;
  - `max_tokens` is 1024.
- The text blocks of the reply are joined and printed to stdout.
- An INFO log line marks the call, and a DEBUG line records the model and token usage.
- If the reply has `stop_reason == "refusal"`, the command raises `EchoRefusedError` with the refusal category.
- API and network errors are not caught.
- Credentials are resolved by the Anthropic SDK (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` or an `ant auth login` profile).

## Out of scope
- Fallback models, retries beyond the SDK defaults, and streaming.
- Live API tests. The real API is checked by running the command by hand.
