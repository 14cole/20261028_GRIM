"""ends_on_windows.py CHECKOUT [times=5]: does the PO Solver tab end without an access violation on Windows? Works on Linux too.

In the Windows run for UPD-278 two of the fourteen scripts of ../UPD-276/on_windows.py ended with exit code 3221225477 (an
access violation) after their last line, both with the rocket first. This repeats them with Python's faulthandler, which tells
where each thread was, and says whether ``os._exit`` at the end of the script had been reached.
"""
import os
import subprocess
import sys
import time

HERE, tree = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(sys.argv[1])
SCRIPT = os.path.join(HERE, "../UPD-275/replaced_file.py")
# Runs the script as it is, but says when it gets to its end, and which threads are still there then.
START = """
import os, runpy, sys, threading
leave = os._exit
def last(code):
    print("LEAVING with", [each.name for each in threading.enumerate()], flush=True)
    leave(code)
os._exit = last
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    times = int(dict(each.split("=") for each in sys.argv[2:]).get("times", 5))
    print(f"Python {sys.version.split()[0]}, {sys.platform}, {os.cpu_count()} processors", flush=True)
    bad = 0
    for method, first in (("po", "rocket"), ("full", "rocket"), ("po", "ball")):
        for again in range(times):
            begun = time.time()
            try:
                done = subprocess.run([sys.executable, "-X", "faulthandler", "-W", "ignore", "-c", START, SCRIPT, tree, method, first],
                                      capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace",
                                      env=dict(os.environ, PYTHONIOENCODING="utf-8"))
                said, wrong, code = done.stdout, done.stderr, done.returncode
            except subprocess.TimeoutExpired as late:
                said, wrong, code = str(late.stdout), str(late.stderr), "not over after 300 s"
            cases = [line for line in said.splitlines() if "replaced by" in line]
            left = [line for line in said.splitlines() if line.startswith("LEAVING")]
            bad += code != 0
            print(f"{method} {first} {again + 1}: {time.time() - begun:.0f} s, exit code {code}, {len(cases)} cases, "
                  f"{sum('solved the right one' in line for line in cases)} right; {left[0] if left else 'the end was NOT reached'}", flush=True)
            if code != 0:
                print("\n".join("      " + line for line in wrong.splitlines() if "propagateSizeHints" not in line)[-6000:], flush=True)
    print(f"=== {bad} did not end as they should", flush=True)


if __name__ == "__main__":
    main()
