"""mutants.py CHECKOUT_TO_CHANGE [WORD]: do the tests of UPD-281 notice when one of its parts is lost?

Changes one place at a time in a checkout that nobody else uses, runs the new tests (three in the first commit and in
the trial, four in the second commit), and puts the file back.
With WORD only the cases whose name has it.
"""
import os
import pathlib
import subprocess
import sys

tree = pathlib.Path(sys.argv[1]).resolve()
MESH, ROUND = "GRIM_Backend/po/calculation/mesh_estimate.py", "GRIM_Backend/po/calculation/round_body.py"
CASES = [
    ("nothing changed", MESH, "", ""),
    ("not in the whole estimate", MESH, "        if round_body:\n            edges = _real_edges(", "        if False:\n            edges = _real_edges("),
    ("not in the round body's own", MESH, "edges = _real_edges(estimate.edges_at(frequencies, cancel_check), body, alone.triangles)._replace",
     "edges = estimate.edges_at(frequencies, cancel_check)._replace"),
    ("rims not kept", MESH, "real = around | border | ", "real = border | "),
    ("borders of coatings not kept", MESH, "real = around | border | ", "real = around | "),
    ("one piece of the skin is enough", MESH, "triangles[edges.face]).all(axis=1)", "triangles[edges.face]).any(axis=1)"),
    ("direction up to 45 degrees", MESH, "_AROUND_THE_AXIS = 0.95", "_AROUND_THE_AXIS = 0.71"),
    ("depth at the middle not looked at", ROUND, "_FLATS_DEEP * flat).all(axis=-1)", "_FLATS_DEEP * flat)[..., :3].all(axis=-1)"),
    ("one corner on the outline is enough", ROUND, "_FLATS_DEEP * flat).all(axis=-1)", "_FLATS_DEEP * flat).any(axis=-1)"),
    ("no allowance for the mesh's flats", ROUND, "_FLATS_DEEP = 2.0", "_FLATS_DEEP = 0.0"),
    ("ten times that allowance", ROUND, "_FLATS_DEEP = 2.0", "_FLATS_DEEP = 20.0"),
    ("which way a triangle faces doesn't count", ROUND, "    return near & (np.einsum(", "    return near | False & (np.einsum("),
    # the first commit's limit
    ("it may lean by 25 degrees only", ROUND, "_LEANS = 0.5", "_LEANS = 0.906"),
    # the closer limit
    ("which way a triangle faces doesn't matter", ROUND, "    return near & (angle[..., 3] <", "    return near | False & (angle[..., 3] <"),
    ("60 degrees for all, as in the first commit", ROUND, "np.minimum(angle[..., :3].max(axis=-1) + _LEANS, _MOST_LEANT)", "_MOST_LEANT"),
    # the same in the second commit, which has an own way to write it
    ("which way a triangle faces doesn't matter", ROUND, "    return near & (_angle(skin[..., 3, :], own) <", "    return near | False & (_angle(skin[..., 3, :], own) <"),
    ("60 degrees for all, as in the first commit", ROUND, "np.minimum(turns + _LEANS, _MOST_LEANT)", "_MOST_LEANT"),
    ("no largest angle", ROUND, "np.minimum(turns + _LEANS, _MOST_LEANT)", "turns + _LEANS"),
    ("the turn of the skin left out", ROUND, "np.minimum(turns + _LEANS, _MOST_LEANT)", "_LEANS"),
    # both
    ("30 degrees more than the skin turns", ROUND, "math.radians(5.0), math.radians(60.0)", "math.radians(30.0), math.radians(60.0)"),
    ("10 degrees less than the skin turns", ROUND, "math.radians(5.0), math.radians(60.0)", "math.radians(-10.0), math.radians(60.0)"),
    ("25 degrees at most", ROUND, "math.radians(5.0), math.radians(60.0)", "math.radians(5.0), math.radians(25.0)"),
    ("at the corners themselves", ROUND, "triangles + 0.1 * (middle - triangles)", "triangles + 0.0 * (middle - triangles)"),
]
TESTS = ["Edges.test_irregular_triangles_make_none", "Edges.test_those_that_the_body_has_stay",
         "Edges.test_a_plate_through_a_pointed_tip_is_no_skin", "RoundBodyFile.test_irregular_triangles_change_nothing"]
have = (tree / "GRIM_Backend/tests/test_assembly_round_body.py").read_text(encoding="utf-8")
TESTS = [test for test in TESTS if f"def {test.split('.')[1]}(" in have]
for name, file, old, new in CASES:
    if len(sys.argv) > 2 and sys.argv[2] not in name:
        continue
    path = tree / file
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if old and not text.count(old):
        print(f"{name}: not in this version", flush=True)
        continue
    assert not old or text.count(old) == 1, (name, text.count(old))
    try:
        changed = text.replace(old, new) if old else text
        path.write_bytes((changed.replace("\n", "\r\n") if crlf else changed).encode("utf-8"))
        runs = [subprocess.Popen([sys.executable, "-W", "ignore", "-m", "unittest", "-q", f"GRIM_Backend.tests.test_assembly_round_body.{test}"],
                                 cwd=tree, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                                 env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"}) for test in TESTS]
        told = []
        for run in runs:
            said = run.communicate(timeout=300)[1]
            why = [line for line in said.splitlines() if line.startswith(("AssertionError", "TypeError", "ValueError", "IndexError"))]
            told.append("passes" if run.returncode == 0 else "FAILS " + (why or ["?"])[0][:70])
        print(f"{name}: {' | '.join(told)}", flush=True)
    finally:
        path.write_bytes(raw)
