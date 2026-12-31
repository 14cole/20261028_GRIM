"""on_windows.py CHECKOUT: the PO Solver tab with meshes that are replaced while it reads them, for a Windows runner. Works on Linux too.

The scripts of UPD-275 (replaced_file.py, odd_drives.py) and random clicks (toggles.py), one after the other. About ten minutes.
"""
import os
import subprocess
import sys
import time

HERE, tree = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(sys.argv[1])


def python(*arguments, limit=300):
    begun = time.time()
    try:
        done = subprocess.run([sys.executable, "-W", "ignore", *map(str, arguments)], capture_output=True, text=True, timeout=limit,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"), encoding="utf-8", errors="replace")
        said, code = done.stdout + done.stderr[-1500:], done.returncode
    except subprocess.TimeoutExpired as late:
        said, code = f"{late.stdout}", f"WRONG not over after {limit} s"
    lines = [line for line in said.strip().splitlines() if "propagateSizeHints" not in line]
    print("\n".join("   " + line for line in lines) + f"\n   ({time.time() - begun:.0f} s, exit code {code})", flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Python {sys.version.split()[0]}, {sys.platform}, {os.cpu_count()} processors", flush=True)
    for method in ("full", "po"):
        for first in ("ball", "rocket"):
            print(f"replaced_file.py {method} {first}", flush=True)
            python(os.path.join(HERE, "../UPD-275/replaced_file.py"), tree, method, first)
    for drive in ("slow", "numbers"):
        print(f"odd_drives.py {drive}", flush=True)
        python(os.path.join(HERE, "../UPD-275/odd_drives.py"), tree, drive)
    for seed in range(1, 9):
        print(f"toggles.py {seed}", flush=True)
        python(os.path.join(HERE, "toggles.py"), tree, seed, "seconds=25")


if __name__ == "__main__":
    main()
