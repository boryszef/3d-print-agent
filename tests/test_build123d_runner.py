from pathlib import Path

import pytest

from print_agent.tools.build123d_runner import RunnerSettings, ScriptError, run_build123d

CUBE_CODE = "from build123d import Box\nresult = Box(10, 10, 10)\n"


@pytest.fixture
def settings(tmp_path: Path) -> RunnerSettings:
    return RunnerSettings(output_dir=tmp_path / "output", timeout_s=60)


def test_cube_is_exported_to_stl(settings: RunnerSettings) -> None:
    stl = run_build123d(CUBE_CODE, "cube", settings)

    assert stl == settings.output_dir / "cube.stl"
    assert stl.stat().st_size > 0


def test_script_exception_is_reported(settings: RunnerSettings) -> None:
    with pytest.raises(ScriptError, match="ZeroDivisionError"):
        run_build123d("1 / 0\n", "broken", settings)


def test_missing_result_is_reported(settings: RunnerSettings) -> None:
    with pytest.raises(ScriptError, match="result"):
        run_build123d("from build123d import Box\nBox(10, 10, 10)\n", "noresult", settings)


def test_slow_script_times_out(tmp_path: Path) -> None:
    settings = RunnerSettings(output_dir=tmp_path / "output", timeout_s=0.5)

    with pytest.raises(ScriptError, match="timed out"):
        run_build123d("import time\ntime.sleep(5)\n", "slow", settings)


def test_name_with_path_separators_is_rejected(settings: RunnerSettings) -> None:
    with pytest.raises(ValueError):
        run_build123d(CUBE_CODE, "../evil", settings)

    assert not (settings.output_dir.parent / "evil.stl").exists()
