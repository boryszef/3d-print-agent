# print-agent

print-agent is an interactive Claude agent that designs 3D-printable models with
[build123d](https://github.com/gumyr/build123d).

> Status: scaffold only. `print-agent chat` does nothing useful yet. See
> [docs/requirements.md](docs/requirements.md) for the plan.

## Setup

```bash
uv sync
uv run pre-commit install
```

### Authentication

The Anthropic SDK finds credentials on its own. Use any of these:
- export `ANTHROPIC_API_KEY`;
- copy `.env.example` to `.env`, fill in the key and run commands with
  `uv run --env-file .env print-agent ...`;
- run `ant auth login`, which needs Anthropic's `ant` CLI rather than Apache Ant.

## Usage

```bash
uv run print-agent chat [--model claude-opus-5-5] [--out output/]
uv run print-agent -v chat   # debug logging
uv run print-agent echo "hello, world!"   # check that the Claude API works
```

## Development

```bash
uv run pytest
uv run pre-commit run --all-files   # ruff, ruff format, mypy, vulture
```

## Layout

```
src/print_agent/
  cli.py                   # click entry point, logging setup
  config.py                # Settings
  agent.py                 # Claude Tool Runner session (placeholder)
  prompts.py               # system prompt (placeholder)
  tools/build123d_runner.py  # build123d script execution tool (placeholder)
tests/
docs/requirements.md
```
