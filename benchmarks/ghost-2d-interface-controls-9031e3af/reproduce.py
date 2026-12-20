"""Replay one research control in a new output folder on Linux."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CASES = {
    "ring": (400, 2560, ("F", "C28", "C29", "C30")),
    "lo": (100, 1536, ("A1", "C1", "C2", "A2")),
    "ecc": (400, 2560, ("A1", "C1", "C2", "A2")),
    "mid": (400, 2304, ("A1", "C1")),
    "hi": (400, 2400, ("C1",)),
    "refusal": (400, 2400, ("A1",)),
    "slim": (100, 1536, ("A1", "C1", "C2", "A2")),
    "smoke": (100, 384, ("A1", "C1")),
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("tree", type=Path, help="Patched repository root")
parser.add_argument("case", choices=CASES)
parser.add_argument("output", type=Path, help="A new directory")
args = parser.parse_args()
if not __debug__:
    raise SystemExit("Replay needs assertions enabled.")
root = args.tree.resolve(strict=True)
if not (root / "tools/GHOST/ghost_backend").is_dir():
    raise SystemExit("Expected the repository root.")
args.output.mkdir(parents=True, exist_ok=False)
eps, sides, cells = CASES[args.case]
prefix = args.case + "-"
env = dict(os.environ, OFFSET_TEST=str(int(args.case != "ring")),
           SLIM=str(int(args.case == "slim")), PYTHONDONTWRITEBYTECODE="1")
env.pop("PYTHONPATH", None)

def launch(tag, streams, flags, dense=False):
    cmd = [sys.executable, str(HERE / "run.py"), str(root),
           f"circle_{eps}_{sides}", "dense" if dense else "weighted",
           tag, "refs=1" if dense else "save=1", "split=1",
           "rhs=off" if dense else "rhs=auto", *flags]
    subprocess.run(cmd, cwd=args.output, check=True,
                   env=dict(env, TRACES=json.dumps(streams)))

with tempfile.TemporaryDirectory() as scratch:
    traces = {}
    for cell in cells:
        seed = int(cell[1:]) if args.case == "ring" and cell.startswith("C") else 28
        flags = [f"fitseed={seed}"]
        if cell != "F":
            flags.append("variant=x2_1")
        if not cell.startswith("A"):
            flags.append("nested_flux=1")
        name = prefix + cell
        traces[name] = str(Path(scratch).resolve() / name)
        launch(name, {name: traces[name]}, flags)
    launch(prefix + "lu", traces, ["fitseed=28"], dense=True)
subprocess.run([sys.executable, str(HERE / "details.py")],
               cwd=args.output, env=env, check=True)
