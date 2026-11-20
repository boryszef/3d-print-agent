"""Runtime settings.

API credentials are not handled here: the Anthropic SDK resolves them itself
(``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN`` or an ``ant auth login`` profile).
"""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_OUTPUT_DIR = Path("output")


@dataclass(frozen=True)
class Settings:
    model: str
    output_dir: Path
