"""Run build123d model files in a subprocess and export the part to STL."""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

DEFAULT_TIMEOUT_S = 60.0
BUILD_DIR = "build"
_HARNESS_MODULE = "print_agent.tools.harness"


@dataclass(frozen=True)
class RunnerSettings:
    project_root: Path
    timeout_s: float


class ScriptError(Exception):
    """The model script failed; the message is meant for whoever fixes the model."""


def build_model_file(model: Path, settings: RunnerSettings) -> Path:
    root = settings.project_root.resolve()
    source = _validated_model_path(model, root)
    stl = root / BUILD_DIR / source.relative_to(root).with_suffix(".stl")
    stl.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Building {}", source.relative_to(root))
    try:
        completed = subprocess.run(
            [sys.executable, "-m", _HARNESS_MODULE, str(source), str(stl)],
            capture_output=True,
            text=True,
            timeout=settings.timeout_s,
            cwd=root,
        )
    except subprocess.TimeoutExpired as error:
        raise ScriptError(f"Script timed out after {settings.timeout_s} s.") from error

    logger.debug("Harness exit code: {}", completed.returncode)
    if completed.returncode != 0:
        raise ScriptError(completed.stderr)

    logger.debug("Wrote {} ({} bytes)", stl, stl.stat().st_size)
    return stl


def _validated_model_path(model: Path, root: Path) -> Path:
    source = (root / model).resolve()
    if not source.is_relative_to(root):
        raise ValueError(f"{model} is outside the project ({root}).")
    if source.suffix != ".py":
        raise ValueError(f"{model} is not a .py file.")
    if not source.is_file():
        raise ValueError(f"{model} not found.")
    return source
