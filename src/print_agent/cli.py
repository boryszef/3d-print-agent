"""Command-line entry point."""

import sys
from pathlib import Path

import click
from loguru import logger

from print_agent.server import server
from print_agent.tools.build123d_runner import (
    DEFAULT_TIMEOUT_S,
    BuildResult,
    GeometryReport,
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


_NO_CHECKS = click.option(
    "--no-checks",
    is_flag=True,
    help="Skip the validity and design checks, which can take minutes on a detailed part.",
)


@main.command()
@click.argument("model", type=click.Path(path_type=Path))
@_NO_CHECKS
def build(model: Path, no_checks: bool) -> None:
    """Build MODEL (a .py file in the current project) into build/<path>.stl and report it."""
    built = _build(model, render=False, checks=not no_checks)
    click.echo(built.stl)
    click.echo(_format_report(built.report))


@main.command()
@click.argument("model", type=click.Path(path_type=Path))
@_NO_CHECKS
def render(model: Path, no_checks: bool) -> None:
    """Build MODEL and draw hidden-line views into build/<path>.png."""
    built = _build(model, render=True, checks=not no_checks)
    click.echo(built.png)
    click.echo(_format_report(built.report))


def _build(model: Path, render: bool, checks: bool) -> BuildResult:
    settings = RunnerSettings(project_root=Path.cwd(), timeout_s=DEFAULT_TIMEOUT_S)
    try:
        return build_model_file(model, settings, render=render, checks=checks)
    except (ScriptError, ValueError) as error:
        raise click.ClickException(str(error)) from error


def _format_report(report: GeometryReport) -> str:
    size = " × ".join(f"{value:.3f}" for value in report.size)
    validity = {True: "valid", False: "INVALID", None: "validity not checked"}[report.valid]
    plate = "yes" if report.on_build_plate else f"no (min z = {report.bbox_min[2]:.3f})"
    return "\n".join(
        [
            f"size      {size} mm",
            f"volume    {report.volume:.3f} mm³",
            f"solids    {report.solids} ({validity})",
            f"on plate  {plate}",
            *_format_warnings(report),
        ]
    )


def _format_warnings(report: GeometryReport) -> list[str]:
    if report.warnings is None:
        return ["warnings  not checked"]
    if not report.warnings:
        return ["warnings  none"]
    lines = [f"{warning.check}: {warning.message}" for warning in report.warnings]
    return [f"warnings  {lines[0]}", *(f"          {line}" for line in lines[1:])]
