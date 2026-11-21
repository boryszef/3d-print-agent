"""The design guide ships inside the package, and its example model really builds."""

import re
from importlib.resources import files
from pathlib import Path

from print_agent.tools.build123d_runner import RunnerSettings, build_model_file


def _guide() -> str:
    return files("print_agent").joinpath("design_guide.md").read_text(encoding="utf-8")


def test_guide_has_its_sections() -> None:
    guide = _guide()

    for heading in ("## Workflow", "## Coordinates", "## Printability", "## build123d idioms"):
        assert heading in guide


def test_guide_example_model_builds_on_the_plate(tmp_path: Path) -> None:
    match = re.search(r"```python\n(.*?)```", _guide(), re.DOTALL)
    assert match is not None
    (tmp_path / "example.py").write_text(match.group(1))

    built = build_model_file(
        Path("example.py"), RunnerSettings(project_root=tmp_path, timeout_s=60)
    )

    assert built.report.solids == 1
    assert built.report.valid
    assert built.report.on_build_plate
