"""Run build123d model files in a subprocess, export the part to STL and report its geometry."""

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

DEFAULT_TIMEOUT_S = 180.0
BUILD_DIR = "build"
_HARNESS_MODULE = "print_agent.tools.harness"


@dataclass(frozen=True)
class RunnerSettings:
    project_root: Path
    timeout_s: float


Vector = tuple[float, float, float]


@dataclass(frozen=True)
class DesignWarning:
    """A printability finding; advice for whoever fixes the model, not an error."""

    check: str
    message: str
    location: Vector | None


@dataclass(frozen=True)
class GeometryReport:
    """Facts about the built part; lengths in mm. See docs/build_model.md."""

    bbox_min: Vector
    bbox_max: Vector
    size: Vector
    volume: float
    solids: int
    valid: bool | None  # None when the build skipped the checks
    on_build_plate: bool
    warnings: tuple[DesignWarning, ...] | None  # None when the build skipped the checks


@dataclass(frozen=True)
class BuildResult:
    stl: Path
    report: GeometryReport
    png: Path | None = None


class ScriptError(Exception):
    """The model script failed; the message is meant for whoever fixes the model."""


def build_model_file(
    model: Path, settings: RunnerSettings, render: bool = False, checks: bool = True
) -> BuildResult:
    root = settings.project_root.resolve()
    source = _validated_model_path(model, root)
    stl = root / BUILD_DIR / source.relative_to(root).with_suffix(".stl")
    stl.parent.mkdir(parents=True, exist_ok=True)
    _ignore_build_dir(root / BUILD_DIR)
    png = stl.with_suffix(".png") if render else None
    command = [sys.executable, "-m", _HARNESS_MODULE, str(source), str(stl)]
    if png is not None:
        command += ["--png", str(png)]
    if not checks:
        command.append("--no-checks")

    logger.info("Building {}", source.relative_to(root))
    try:
        completed = subprocess.run(
            command,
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
    return BuildResult(stl=stl, report=_parse_report(completed.stdout), png=png)


def _parse_report(stdout: str) -> GeometryReport:
    try:
        data = json.loads(stdout)
        return GeometryReport(
            bbox_min=_vector(data["bbox_min"]),
            bbox_max=_vector(data["bbox_max"]),
            size=_vector(data["size"]),
            volume=float(data["volume"]),
            solids=int(data["solids"]),
            valid=None if data["valid"] is None else bool(data["valid"]),
            on_build_plate=bool(data["on_build_plate"]),
            warnings=None if data["warnings"] is None else _warnings(data["warnings"]),
        )
    except (ValueError, KeyError, TypeError) as error:
        raise ScriptError(f"Malformed geometry report from the harness: {stdout!r}") from error


def _warnings(items: list[dict[str, Any]]) -> tuple[DesignWarning, ...]:
    return tuple(
        DesignWarning(
            check=str(item["check"]),
            message=str(item["message"]),
            location=None if item["location"] is None else _vector(item["location"]),
        )
        for item in items
    )


def _vector(values: list[float]) -> Vector:
    x, y, z = (float(value) for value in values)
    return (x, y, z)


def _ignore_build_dir(build_dir: Path) -> None:
    """Make build/ ignore itself, so a fresh model repo needs no .gitignore setup."""
    gitignore = build_dir / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("*\n")


def _validated_model_path(model: Path, root: Path) -> Path:
    source = (root / model).resolve()
    if not source.is_relative_to(root):
        raise ValueError(f"{model} is outside the project ({root}).")
    if source.suffix != ".py":
        raise ValueError(f"{model} is not a .py file.")
    if not source.is_file():
        raise ValueError(f"{model} not found.")
    return source
