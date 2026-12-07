from pathlib import Path

import pytest
from PIL import Image

from print_agent.tools.build123d_runner import (
    DesignWarning,
    RunnerSettings,
    ScriptError,
    build_model_file,
)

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

    stl = build_model_file(Path("models/cube.py"), settings).stl

    assert stl == settings.project_root / "build" / "models" / "cube.stl"
    assert stl.stat().st_size > 0


def test_render_writes_png_next_to_stl(settings: RunnerSettings) -> None:
    _write(settings.project_root, "models/cube.py", CUBE_CODE)

    built = build_model_file(Path("models/cube.py"), settings, render=True)

    assert built.png == settings.project_root / "build" / "models" / "cube.png"
    with Image.open(built.png) as image:
        assert image.format == "PNG"


def test_build_without_render_makes_no_png(settings: RunnerSettings) -> None:
    _write(settings.project_root, "models/cube.py", CUBE_CODE)

    built = build_model_file(Path("models/cube.py"), settings)

    assert built.png is None
    assert not (settings.project_root / "build" / "models" / "cube.png").exists()


def test_build_folder_ignores_itself(settings: RunnerSettings) -> None:
    _write(settings.project_root, "cube.py", CUBE_CODE)

    build_model_file(Path("cube.py"), settings)

    assert (settings.project_root / "build" / ".gitignore").read_text() == "*\n"


def test_existing_build_gitignore_is_kept(settings: RunnerSettings) -> None:
    _write(settings.project_root, "cube.py", CUBE_CODE)
    _write(settings.project_root, "build/.gitignore", "*.stl\n")

    build_model_file(Path("cube.py"), settings)

    assert (settings.project_root / "build" / ".gitignore").read_text() == "*.stl\n"


def test_model_at_project_root_is_built_into_build(settings: RunnerSettings) -> None:
    _write(settings.project_root, "cube.py", CUBE_CODE)

    stl = build_model_file(Path("cube.py"), settings).stl

    assert stl == settings.project_root / "build" / "cube.stl"


def test_report_describes_centred_box(settings: RunnerSettings) -> None:
    _write(settings.project_root, "box.py", "from build123d import Box\nresult = Box(10, 20, 30)\n")

    report = build_model_file(Path("box.py"), settings).report

    assert report.size == pytest.approx((10, 20, 30))
    assert report.bbox_min == pytest.approx((-5, -10, -15))
    assert report.bbox_max == pytest.approx((5, 10, 15))
    assert report.volume == pytest.approx(6000)
    assert report.solids == 1
    assert report.valid
    assert not report.on_build_plate


def test_report_carries_design_warnings(settings: RunnerSettings) -> None:
    code = (
        "from build123d import Align, Box, Pos\n"
        "ON = (Align.CENTER, Align.CENTER, Align.MIN)\n"
        "result = Box(20, 20, 20, align=ON) - Pos(0, 0, 1) * Box(18, 18, 20, align=ON)\n"
    )
    _write(settings.project_root, "cup.py", code)

    report = build_model_file(Path("cup.py"), settings).report

    assert report.valid is True
    assert report.warnings is not None
    assert [warning.check for warning in report.warnings] == ["thin_wall"]
    assert isinstance(report.warnings[0], DesignWarning)
    assert "1.2 mm" in report.warnings[0].message


def test_build_without_checks_reports_them_as_unknown(settings: RunnerSettings) -> None:
    code = (
        "from build123d import Align, Box, Pos\n"
        "ON = (Align.CENTER, Align.CENTER, Align.MIN)\n"
        "result = Box(20, 20, 20, align=ON) - Pos(0, 0, 1) * Box(18, 18, 20, align=ON)\n"
    )
    _write(settings.project_root, "cup.py", code)

    report = build_model_file(Path("cup.py"), settings, checks=False).report

    assert report.valid is None
    assert report.warnings is None
    assert report.solids == 1


def test_report_detects_part_on_build_plate(settings: RunnerSettings) -> None:
    code = (
        "from build123d import Align, Box\n"
        "result = Box(10, 10, 10, align=(Align.CENTER, Align.CENTER, Align.MIN))\n"
    )
    _write(settings.project_root, "box.py", code)

    report = build_model_file(Path("box.py"), settings).report

    assert report.on_build_plate


def test_report_counts_disjoint_solids(settings: RunnerSettings) -> None:
    code = (
        "from build123d import Box, Pos\n"
        "result = Box(10, 10, 10) + Pos(20, 0, 0) * Box(10, 10, 10)\n"
    )
    _write(settings.project_root, "two.py", code)

    report = build_model_file(Path("two.py"), settings).report

    assert report.solids == 2


def test_model_print_does_not_corrupt_report(settings: RunnerSettings) -> None:
    _write(settings.project_root, "noisy.py", 'print("hello")\n' + CUBE_CODE)

    report = build_model_file(Path("noisy.py"), settings).report

    assert report.size == pytest.approx((10, 10, 10))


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
