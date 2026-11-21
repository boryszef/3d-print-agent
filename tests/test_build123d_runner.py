from pathlib import Path

import pytest

from print_agent.tools.build123d_runner import RunnerSettings, ScriptError, build_model_file

CUBE_CODE = "from build123d import Box\nresult = Box(10, 10, 10)\n"


@pytest.fixture
def settings(tmp_path: Path) -> RunnerSettings:
    return RunnerSettings(project_root=tmp_path, timeout_s=60)


def _write(root: Path, relative: str, code: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code)
    return path


def test_model_in_subfolder_is_built_into_build_mirror(settings: RunnerSettings) -> None:
    _write(settings.project_root, "models/cube.py", CUBE_CODE)

    stl = build_model_file(Path("models/cube.py"), settings)

    assert stl == settings.project_root / "build" / "models" / "cube.stl"
    assert stl.stat().st_size > 0


def test_model_at_project_root_is_built_into_build(settings: RunnerSettings) -> None:
    _write(settings.project_root, "cube.py", CUBE_CODE)

    stl = build_model_file(Path("cube.py"), settings)

    assert stl == settings.project_root / "build" / "cube.stl"


def test_script_exception_is_reported_with_model_file(settings: RunnerSettings) -> None:
    _write(settings.project_root, "models/broken.py", "1 / 0\n")

    with pytest.raises(ScriptError, match=r"(?s)broken\.py.*ZeroDivisionError"):
        build_model_file(Path("models/broken.py"), settings)


def test_missing_result_is_reported(settings: RunnerSettings) -> None:
    _write(settings.project_root, "noresult.py", "from build123d import Box\nBox(10, 10, 10)\n")

    with pytest.raises(ScriptError, match="result"):
        build_model_file(Path("noresult.py"), settings)


def test_slow_model_times_out(tmp_path: Path) -> None:
    settings = RunnerSettings(project_root=tmp_path, timeout_s=0.5)
    _write(tmp_path, "slow.py", "import time\ntime.sleep(5)\n")

    with pytest.raises(ScriptError, match="timed out"):
        build_model_file(Path("slow.py"), settings)


def test_model_outside_project_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    _write(tmp_path, "outside.py", CUBE_CODE)
    settings = RunnerSettings(project_root=project, timeout_s=60)

    with pytest.raises(ValueError, match="outside the project"):
        build_model_file(Path("../outside.py"), settings)


def test_non_python_file_is_rejected(settings: RunnerSettings) -> None:
    _write(settings.project_root, "cube.txt", CUBE_CODE)

    with pytest.raises(ValueError, match=r"\.py"):
        build_model_file(Path("cube.txt"), settings)


def test_missing_file_is_rejected(settings: RunnerSettings) -> None:
    with pytest.raises(ValueError, match="not found"):
        build_model_file(Path("missing.py"), settings)
