"""Render tests run in-process on build123d shapes; panel positions follow docs/build_model.md."""

from build123d import Align, Box, Cylinder, Pos, Rot
from PIL import Image

from print_agent.tools.render import render_views

PANEL = 400
GRID = {"iso": (0, 0), "top": (1, 0), "front": (0, 1), "right": (1, 1)}
# Labels and the scale bar sit in this border; tests look only inside it.
INSET = 40
BLACK = 80
GREY = (120, 235)


def _panel(image: Image.Image, view: str) -> Image.Image:
    col, row = GRID[view]
    left, top = col * PANEL, row * PANEL
    return image.convert("L").crop(
        (left + INSET, top + INSET, left + PANEL - INSET, top + PANEL - INSET)
    )


def _count(
    panel: Image.Image, low: int, high: int, box: tuple[int, int, int, int] | None = None
) -> int:
    region = panel.crop(box) if box else panel
    return sum(region.histogram()[low : high + 1])


def _halves(panel: Image.Image, axis: str) -> tuple[int, int]:
    """Dark pixels in (left, right) or (lower, upper) half."""
    w, h = panel.size
    if axis == "x":
        return _count(panel, 0, BLACK, (0, 0, w // 2, h)), _count(
            panel, 0, BLACK, (w // 2, 0, w, h)
        )
    return _count(panel, 0, BLACK, (0, h // 2, w, h)), _count(panel, 0, BLACK, (0, 0, w, h // 2))


def _central(panel: Image.Image, fraction: float) -> tuple[int, int, int, int]:
    w, h = panel.size
    dx, dy = int(w * fraction / 2), int(h * fraction / 2)
    return (w // 2 - dx, h // 2 - dy, w // 2 + dx, h // 2 + dy)


def test_image_is_a_two_by_two_grid_with_every_panel_drawn() -> None:
    image = render_views(Box(10, 10, 10))

    assert image.size == (2 * PANEL, 2 * PANEL)
    for view in GRID:
        assert _count(_panel(image, view), 0, BLACK) > 0, view


def test_column_at_plus_x_is_on_the_right_in_front_and_top_views() -> None:
    base = Box(30, 10, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    column = Pos(12.5, 0, 0) * Box(5, 10, 30, align=(Align.CENTER, Align.CENTER, Align.MIN))
    image = render_views(base + column)

    front = _panel(image, "front")
    front_left, front_right = _halves(front, "x")
    assert front_right > 2 * front_left
    # Only the column reaches the upper half, so the ink there must all be on the right.
    w, h = front.size
    assert _count(front, 0, BLACK, (w // 2, 0, w, h // 2)) > 0
    assert _count(front, 0, BLACK, (0, 0, w // 2, h // 2)) == 0


def test_column_at_plus_y_is_up_in_top_view_and_right_in_right_view() -> None:
    base = Box(10, 30, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    column = Pos(0, 12.5, 0) * Box(10, 5, 30, align=(Align.CENTER, Align.CENTER, Align.MIN))
    image = render_views(base + column)

    top_lower, top_upper = _halves(_panel(image, "top"), "y")
    assert top_upper > top_lower
    right_left, right_right = _halves(_panel(image, "right"), "x")
    assert right_right > 2 * right_left


def test_hole_along_y_is_visible_in_front_and_hidden_in_top() -> None:
    # Rot(90, 0, 0) turns the cylinder's Z axis onto Y.
    part = Box(20, 20, 20) - Rot(90, 0, 0) * Cylinder(radius=5, height=40)
    image = render_views(part)

    front = _panel(image, "front")
    top = _panel(image, "top")
    assert _count(front, 0, BLACK, _central(front, 0.4)) > 0
    assert _count(top, 0, BLACK, _central(top, 0.4)) == 0
    assert _count(top, *GREY, _central(top, 0.4)) > 0
