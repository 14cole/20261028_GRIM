"""mutants.py CHECKOUT_TO_CHANGE: do the tests of UPD-280 notice when one of its parts is lost?

Changes one line at a time in a checkout that nobody else uses, runs the two tests that belong to the number, and puts
the line back.
"""
import os
import pathlib
import subprocess
import sys

tree = pathlib.Path(sys.argv[1]).resolve()
MESH, TAB = "GRIM_Backend/po/calculation/mesh_estimate.py", "GRIM_Backend/po/workspace.py"
CASES = [
    ("nothing changed", MESH, "", ""),
    ("5% of the round skin", MESH, "_HARDLY_ROUND = 0.004, 0.01, 1e-7", "_HARDLY_ROUND = 0.004, 0.05, 1e-7"),
    ("another limit, 1/225", MESH, "_HARDLY_ROUND = 0.004, 0.01, 1e-7", "_HARDLY_ROUND = 0.00444, 0.01, 1e-7"),
    ("round skin from 1e-5 on", MESH, "_HARDLY_ROUND = 0.004, 0.01, 1e-7", "_HARDLY_ROUND = 0.004, 0.01, 1e-5"),
    ("bevels count", MESH, "creases |= _single_bends(*sides, 1.0, _ROUND_DEG, (triangles, head)) | _between_faces",
     "creases |= _between_faces"),
    ("flat sides of a body count", MESH, "(triangles, head)) | _between_faces(turn, *sides[2:])", "(triangles, head))"),
    ("share of the whole skin", MESH, "_COARSE_SHARE * area.sum()", "_COARSE_SHARE * self.area.sum()"),
    ("rounded up", MESH, "math.floor(ghz / digit * (1.0 + 1e-9))", "math.ceil(ghz / digit * (1.0 - 1e-9))"),
    ("the run rounds otherwise", MESH, "limit = two_digits(shape.coarse_above_ghz())", "limit = shape.coarse_above_ghz()"),
    ("infinite until the shape is known", TAB, "good_to_ghz = None ", "good_to_ghz = math.inf "),
    ("the text keeps to one line", TAB, '        self.mesh_size = self._hint("")\n',
     '        self.mesh_size = self._hint("")\n        self.mesh_size.setWordWrap(False)\n'),
]
runs = [("GRIM_Backend.tests.test_assembly_mesh", "fine_enough"), ("GRIM_Backend.tests.test_po_solver", "tells_how_fine")]
for name, file, old, new in CASES:
    path = tree / file
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    assert not old or text.count(old) == 1, (name, text.count(old))
    try:
        changed = text.replace(old, new) if old else text
        path.write_bytes((changed.replace("\n", "\r\n") if crlf else changed).encode("utf-8"))
        told = []
        for module, test in runs:
            done = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "-q", module, "-k", test], cwd=tree,
                                  capture_output=True, text=True, timeout=200, env={
                                      **os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"})
            said = [line for line in done.stderr.splitlines() if line.startswith(("FAIL:", "ERROR:", "AssertionError"))]
            told.append("passes" if done.returncode == 0 else "FAILS " + " ".join(said)[:150])
        print(f"{name}: {' | '.join(told)}", flush=True)
    finally:
        path.write_bytes(raw)
