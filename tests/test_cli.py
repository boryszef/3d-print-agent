from click.testing import CliRunner

from print_agent.cli import main


def test_help_lists_serve_command() -> None:
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "serve" in result.output
    assert "chat" not in result.output


def test_unknown_option_is_rejected() -> None:
    result = CliRunner().invoke(main, ["--no-such-option"])

    assert result.exit_code != 0
