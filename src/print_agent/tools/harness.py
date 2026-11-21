"""Subprocess entry point: run a build123d script, export its `result` to STL, report geometry.

Usage: python -m print_agent.tools.harness SCRIPT STL

On success, stdout carries exactly one JSON object: the geometry report.
"""

import contextlib
import json
import runpy
import sys
from typing import Any

from build123d import Shape, export_stl

_DECIMALS = 3
_PLATE_TOLERANCE_MM = 1e-6


def main(script: str, stl: str) -> None:
    # Keep stdout for the report; anything the model prints goes to stderr.
    with contextlib.redirect_stdout(sys.stderr):
        namespace = runpy.run_path(script)
    if "result" not in namespace:
        sys.exit("Script must assign the part to `result`.")
    part = namespace["result"]
    if not export_stl(part, stl):
        sys.exit("STL export failed.")
    print(json.dumps(geometry_report(part)))


def geometry_report(part: Shape[Any]) -> dict[str, Any]:
    box = part.bounding_box()
    return {
        "bbox_min": _vector(box.min),
        "bbox_max": _vector(box.max),
        "size": _vector(box.size),
        "volume": round(part.volume, _DECIMALS),
        "solids": len(part.solids()),
        "valid": bool(part.is_valid),
        "on_build_plate": abs(box.min.Z) <= _PLATE_TOLERANCE_MM,
    }


def _vector(vector: Any) -> list[float]:
    # `+ 0.0` turns -0.0 into 0.0.
    return [
        round(vector.X, _DECIMALS) + 0.0,
        round(vector.Y, _DECIMALS) + 0.0,
        round(vector.Z, _DECIMALS) + 0.0,
    ]


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
