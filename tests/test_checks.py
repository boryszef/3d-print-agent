"""Design checks run in-process on build123d shapes; rules from docs/build_model.md."""

from typing import Any

import pytest
from build123d import Align, Axis, Box, Cylinder, Pos, Rot, chamfer

from print_agent.tools.checks import design_warnings

ON_PLATE = (Align.CENTER, Align.CENTER, Align.MIN)


def _by_check(warnings: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {warning["check"]: warning for warning in warnings}


def test_plain_box_has_no_warnings() -> None:
    assert design_warnings(Box(20, 20, 10, align=ON_PLATE)) == []


def test_part_off_the_plate_gets_no_extra_warnings() -> None:
    assert design_warnings(Box(20, 20, 10)) == []


def test_slab_on_a_post_is_an_overhang() -> None:
    post = Box(10, 10, 20, align=ON_PLATE)
    slab = Pos(0, 0, 20) * Box(40, 10, 5, align=ON_PLATE)

    warning = _by_check(design_warnings(post + slab))["overhang"]

    assert "300.0 mm²" in warning["message"]
    assert "at z = 20.0 mm" in warning["message"]
    assert warning["location"][2] == pytest.approx(20)


def test_overhang_spanning_heights_gives_the_range() -> None:
    post = Box(10, 10, 20, align=ON_PLATE)
    slab = Pos(0, 0, 20) * Box(30, 10, 10, align=ON_PLATE)
    wider = Pos(0, 0, 30) * Box(50, 10, 5, align=ON_PLATE)

    warning = _by_check(design_warnings(post + slab + wider))["overhang"]

    assert "between z = 20.0 and 30.0 mm" in warning["message"]


def test_45_degree_bottom_chamfer_is_not_an_overhang() -> None:
    box = Box(20, 20, 10, align=ON_PLATE)
    part = chamfer(box.edges().group_by(Axis.Z)[0], length=2)

    assert "overhang" not in _by_check(design_warnings(part))


def test_one_millimetre_wall_is_thin() -> None:
    cup = Box(20, 20, 20, align=ON_PLATE) - Pos(0, 0, 1) * Box(18, 18, 20, align=ON_PLATE)

    warning = _by_check(design_warnings(cup))["thin_wall"]

    assert "1.000 mm" in warning["message"]
    assert warning["location"] is not None


def test_two_millimetre_wall_is_fine() -> None:
    cup = Box(20, 20, 20, align=ON_PLATE) - Pos(0, 0, 2) * Box(16, 16, 20, align=ON_PLATE)

    assert "thin_wall" not in _by_check(design_warnings(cup))


def test_cylinder_lying_on_its_side_has_poor_bed_contact() -> None:
    log = Pos(0, 0, 5) * Rot(90, 0, 0) * Cylinder(radius=5, height=20)

    assert "bed_contact" in _by_check(design_warnings(log))
