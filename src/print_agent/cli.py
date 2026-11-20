"""Command-line entry point."""

import sys

import click
from loguru import logger

from print_agent.server import server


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
