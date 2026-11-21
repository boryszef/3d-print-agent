"""Command-line entry point."""

import sys
from pathlib import Path

import click
from loguru import logger

from print_agent.server import server
from print_agent.tools.build123d_runner import (
    DEFAULT_TIMEOUT_S,
    RunnerSettings,
    ScriptError,
    build_model_file,
)


def _configure_logging(verbose: bool) -> None:
    # stdout carries the MCP protocol, so logs must go to stderr.
    logger.remove()
    logger.add(sys.stderr, level="DEBUG" if verbose else "INFO")


@click.group()
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
def main(verbose: bool) -> None:
    """MCP server for designing 3D-printable models with build123d."""
    _configure_logging(verbose)


@main.command()
def serve() -> None:
    """Run the MCP server over stdio."""
    logger.info("Starting print-agent MCP server (stdio)")
    server.run("stdio")


@main.command()
@click.argument("model", type=click.Path(path_type=Path))
def build(model: Path) -> None:
    """Build MODEL (a .py file in the current project) into build/<path>.stl."""
    settings = RunnerSettings(project_root=Path.cwd(), timeout_s=DEFAULT_TIMEOUT_S)
    try:
        stl = build_model_file(model, settings)
    except (ScriptError, ValueError) as error:
        raise click.ClickException(str(error)) from error
    click.echo(stl)
