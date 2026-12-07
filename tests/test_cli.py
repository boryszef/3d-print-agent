from pathlib import Path

import pytest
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


CUBE_CODE = "from build123d import Box\nresult = Box(10, 10, 10)\n"


def test_build_writes_stl_and_prints_path_and_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "cube.py").write_text(CUBE_CODE)

    result = CliRunner().invoke(main, ["build", "models/cube.py"])

    stl = tmp_path / "build" / "models" / "cube.stl"
    assert result.exit_code == 0
    lines = result.stdout.splitlines()
    assert lines[0] == str(stl)
    assert any(line.startswith("size") and "10.000 × 10.000 × 10.000" in line for line in lines)
    assert "warnings  none" in lines
    assert stl.stat().st_size > 0


def test_build_failing_model_exits_with_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "broken.py").write_text("1 / 0\n")

    result = CliRunner().invoke(main, ["build", "broken.py"])

    assert result.exit_code == 1
    assert "ZeroDivisionError" in result.output


def test_build_missing_file_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, ["build", "missing.py"])

    assert result.exit_code == 1
    assert "not found" in result.output


def test_render_writes_png_and_prints_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "cube.py").write_text(CUBE_CODE)

    result = CliRunner().invoke(main, ["render", "models/cube.py"])

    png = tmp_path / "build" / "models" / "cube.png"
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0] == str(png)
    assert png.stat().st_size > 0


def test_build_without_checks_says_so(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "cube.py").write_text(CUBE_CODE)

    result = CliRunner().invoke(main, ["build", "--no-checks", "cube.py"])

    assert result.exit_code == 0
    lines = result.stdout.splitlines()
    assert "solids    1 (validity not checked)" in lines
    assert "warnings  not checked" in lines
