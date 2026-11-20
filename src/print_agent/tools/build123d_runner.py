"""Run Claude-written build123d scripts in a subprocess and export the part to STL."""

import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

_NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]+")
_HARNESS_MODULE = "print_agent.tools.harness"


@dataclass(frozen=True)
class RunnerSettings:
    output_dir: Path
    timeout_s: float


class ScriptError(Exception):
    """The build123d script failed; the message is meant for Claude to act on."""


def run_build123d(code: str, name: str, settings: RunnerSettings) -> Path:
    if not _NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Invalid name {name!r}: use only letters, digits, '_' and '-'.")

    logger.info("Building {}", name)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    stl = settings.output_dir / f"{name}.stl"

    with tempfile.TemporaryDirectory() as workdir:
        script = Path(workdir) / f"{name}.py"
        script.write_text(code)
        logger.debug("Script {}: {} bytes", script, len(code))
        try:
            completed = subprocess.run(
                [sys.executable, "-m", _HARNESS_MODULE, str(script), str(stl)],
                capture_output=True,
                text=True,
                timeout=settings.timeout_s,
            )
        except subprocess.TimeoutExpired as error:
            raise ScriptError(f"Script timed out after {settings.timeout_s} s.") from error

    logger.debug("Harness exit code: {}", completed.returncode)
    if completed.returncode != 0:
        raise ScriptError(completed.stderr)

    logger.debug("Wrote {} ({} bytes)", stl, stl.stat().st_size)
    return stl
