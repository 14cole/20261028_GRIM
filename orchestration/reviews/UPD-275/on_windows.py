"""on_windows.py CHECKOUT: coatings with "Full wave" on this computer, for a Windows runner. Works on Linux too.

A coated ball against its exact series, coated round bodies against GHOST (coated_round.py), coating files used in odd ways
(odd_coatings.py), and the tab with coatings (in_window.py).
"""
import os
import subprocess
import sys
import tempfile
import time

HERE, tree = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(sys.argv[1])


def python(*arguments, limit=1000):
    begun = time.time()
    done = subprocess.run([sys.executable, "-W", "ignore", *map(str, arguments)], capture_output=True, text=True, timeout=limit,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"), encoding="utf-8", errors="replace")
    print("\n".join("   " + line for line in (done.stdout + done.stderr[-1500:]).strip().splitlines()) + f"\n   ({time.time() - begun:.0f} s, exit code {done.returncode})", flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Python {sys.version.split()[0]}, {sys.platform}, {os.cpu_count()} processors", flush=True)
    out = tempfile.mkdtemp()
    for words, arguments in (
            ("the ball", ("coated_round.py", tree, out, "cases=ball", "skins=metal;magnetic;377;5-150j", "ghz=1;2")),
            ("round bodies", ("coated_round.py", tree, out, "cases=thin_disk;can;can/front;thin_disk/face", "skins=magnetic;100", "ghz=1;1.5")),
            ("two coatings", ("coated_round.py", tree, out, "cases=can/front;thin_disk/face", "skins=magnetic|dielectric", "ghz=1;1.5")),
            ("odd coatings", ("odd_coatings.py", tree, "parts=files;units;area;low")),
            ("the tab", ("in_window.py", tree, out))):
        print(words + ":", flush=True)
        try:
            python(os.path.join(HERE, arguments[0]), *arguments[1:])
        except subprocess.TimeoutExpired:
            print("   WRONG: not done in time", flush=True)


if __name__ == "__main__":
    main()
