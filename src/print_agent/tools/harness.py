"""Subprocess entry point: run a build123d script and export its `result` to STL.

Usage: python -m print_agent.tools.harness SCRIPT STL
"""

import runpy
import sys

from build123d import export_stl


def main(script: str, stl: str) -> None:
    namespace = runpy.run_path(script)
    if "result" not in namespace:
        sys.exit("Script must assign the part to `result`.")
    if not export_stl(namespace["result"], stl):
        sys.exit("STL export failed.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
