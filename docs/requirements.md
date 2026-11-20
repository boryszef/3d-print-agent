# print-agent requirements

## Summary
print-agent is an interactive command-line agent. You describe a part in plain language, Claude
writes build123d code for it, the code runs locally and the part is exported for 3D printing. You
then refine the part over more chat turns. The project is currently a scaffold. The decisions below
set the direction for the feature work that follows.

## Decisions
| Area | Decision |
|---|---|
| Agent host | Local loop using the Anthropic Python SDK Tool Runner (`client.beta.messages.tool_runner`) on the Messages API. Everything runs on the user's machine. |
| Model | `claude-opus-5-5` by default. It can be changed with `--model`. |
| Modelling tool | Claude writes a build123d Python script. The tool runs it in a subprocess with a timeout. |
| Output | STL and STEP files are written to the output directory (`--out`, default `output/`). |
| Interface | Interactive chat (REPL) via `print-agent chat`. |
| Credentials | The SDK resolves them (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, or an `ant auth login` profile). The project never stores them. |

## Open items (to be specified per feature)
- The tool result contract: which errors, bounding box, volume and validity checks go back to Claude.
- Printability guidance in the system prompt, such as units, minimum wall thickness and overhangs.
- Subprocess limits: the timeout value and the working directory.
- Chat UX: commands for exiting, saving and listing exports.
