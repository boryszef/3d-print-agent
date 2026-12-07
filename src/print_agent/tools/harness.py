"""Subprocess entry point: run a build123d script, export its `result` to STL, report geometry.

Usage: python -m print_agent.tools.harness SCRIPT STL [--png PNG] [--no-checks]

On success, stdout carries exactly one JSON object: the geometry report.
"""

import argparse
import contextlib
import json
import runpy
import sys
from typing import Any

from build123d import Shape, export_stl

from print_agent.tools.checks import design_warnings
from print_agent.tools.render import render_views

_DECIMALS = 3
_PLATE_TOLERANCE_MM = 1e-6


def main(script: str, stl: str, png: str | None = None, checks: bool = True) -> None:
    # Keep stdout for the report; anything the model prints goes to stderr.
    with contextlib.redirect_stdout(sys.stderr):
        namespace = runpy.run_path(script)
    if "result" not in namespace:
        sys.exit("Script must assign the part to `result`.")
    part = namespace["result"]
    if not export_stl(part, stl):
        sys.exit("STL export failed.")
    if png is not None:
        render_views(part).save(png)
    print(json.dumps(geometry_report(part, checks)))


def geometry_report(part: Shape[Any], checks: bool = True) -> dict[str, Any]:
    """Without checks, `valid` and `warnings` are None: both can take minutes on a detailed part."""
    box = part.bounding_box()
    return {
        "bbox_min": _vector(box.min),
        "bbox_max": _vector(box.max),
        "size": _vector(box.size),
        "volume": round(part.volume, _DECIMALS),
        "solids": len(part.solids()),
        "valid": bool(part.is_valid) if checks else None,
        "on_build_plate": abs(box.min.Z) <= _PLATE_TOLERANCE_MM,
        "warnings": design_warnings(part) if checks else None,
    }


def _vector(vector: Any) -> list[float]:
    # `+ 0.0` turns -0.0 into 0.0.
    return [
        round(vector.X, _DECIMALS) + 0.0,
        round(vector.Y, _DECIMALS) + 0.0,
        round(vector.Z, _DECIMALS) + 0.0,
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("stl")
    parser.add_argument("--png")
    parser.add_argument("--no-checks", action="store_true")
    args = parser.parse_args()
    main(args.script, args.stl, args.png, checks=not args.no_checks)
