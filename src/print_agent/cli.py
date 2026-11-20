"""Command-line entry point."""

import sys
from pathlib import Path

import click
from loguru import logger

from print_agent.config import DEFAULT_MODEL, DEFAULT_OUTPUT_DIR, Settings


def _configure_logging(verbose: bool) -> None:
    logger.remove()
    logger.add(sys.stderr, level="DEBUG" if verbose else "INFO")


@click.group()
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
def main(verbose: bool) -> None:
    """Design 3D-printable models by chatting with Claude."""
    _configure_logging(verbose)


@main.command()
@click.option("--model", default=DEFAULT_MODEL, show_default=True, help="Claude model ID.")
@click.option(
    "--out",
    "output_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_OUTPUT_DIR,
    show_default=True,
    help="Directory for exported STL/STEP files.",
)
def chat(model: str, output_dir: Path) -> None:
    """Start an interactive modelling session."""
    settings = Settings(model=model, output_dir=output_dir)
    logger.debug("Settings: {}", settings)
    logger.info("Chat session is not implemented yet.")
