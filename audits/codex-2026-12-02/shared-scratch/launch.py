"""Enter the public review driver once; leave spawn workers to the solver."""
import runpy
import sys


if __name__ == "__main__":
    script = sys.argv.pop(1)
    sys.argv[0] = script
    runpy.run_path(script, run_name="claude_sweep_driver")
