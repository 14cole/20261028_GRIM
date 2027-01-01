"""signs.py CHECKOUT: what coherent operations do with files that declare the sign of their range phase, or don't.

Made for UPD-282. Prints every pair of declarations with each of the five coherent operations, and then the declared signs of the
.grim files that a checkout brings along. Pairs of opposite signs must be refused, everything else must go on.
"""
import glob
import itertools
import os
import sys
import warnings

import numpy as np

sys.path[:0] = [os.path.abspath(sys.argv[1]), os.path.join(os.path.abspath(sys.argv[1]), "tools", "GHOST")]
from GRIM_Backend.datasets.grid import RcsGrid  # noqa: E402
from GRIM_Backend.datasets.phase_conventions import declared_range_phase_sign, declared_time_sign  # noqa: E402
from GRIM_Backend.datasets.transforms import coherent_divide  # noqa: E402

warnings.simplefilter("ignore")
AZ, EL, GHZ = np.arange(0.0, 50.0, 10.0), np.array([0.0]), np.array([1.0, 2.0])


def grid(extra, seed):
    rng = np.random.default_rng(seed)
    field = rng.normal(size=(5, 1, 2, 1)) + 1j * rng.normal(size=(5, 1, 2, 1)) + 3
    return RcsGrid(AZ, EL, GHZ, ["VV"], field.astype(np.complex64), extra=dict(extra))


OPERATIONS = {"+": lambda a, b: a.coherent_add(b), "+ many": lambda a, b: a.coherent_add_many(a, b), "-": lambda a, b: a.coherent_subtract(b),
              "/": coherent_divide, "mean": lambda a, b: RcsGrid.stitch_many(a, b, policy="coherent-mean")}
DECLARED = {
    "nothing": {}, "range -": {"range_phase_convention": "S~exp(-j*2*k*R)"}, "range +": {"range_phase_convention": "S~exp(+j*2*k*R)"},
    "law -, as Range Cal writes it": {"phase_law": "exp(+j*omega*t); S(range) proportional to exp(-j*2*k*R)"},
    "law + with a true minus and powers of e": {"phase_law": "e^{+j2kR}"}, "one-way law": {"phase_law": "exp(-jkR)"},
    "both signs in one": {"phase_law": "exp(-j2kR) or exp(+j2kR)"}, "time +": {"time_convention": "exp(+jwt)"}, "time -": {"time_convention": "exp(-jwt)"},
    "time - and range +": {"time_convention": "exp(-jwt)", "range_phase_convention": "S~exp(+j*2*k*R)"},
    "a number": {"range_phase_convention": 7.0}, "two values": {"range_phase_convention": np.array(["a", "b"])}, "bytes": {"phase_law": b"exp(+j2kR)"},
    "empty": {"range_phase_convention": ""}, "None": {"range_phase_convention": None}}


def sign(extra):
    try:
        return declared_range_phase_sign(grid(extra, 1)), declared_time_sign(grid(extra, 1))
    except ValueError:
        return None, None


if __name__ == "__main__":
    wrong = count = 0
    for (one, first), (two, second) in itertools.product(DECLARED.items(), repeat=2):
        (r1, t1), (r2, t2) = sign(first), sign(second)
        want = (None not in (r1, r2) and r1 != r2) or (None not in (t1, t2) and t1 != t2)
        for name, operation in OPERATIONS.items():
            count += 1
            try:
                operation(grid(first, 1), grid(second, 2))
                said = ""
            except Exception as exc:
                said = f"{type(exc).__name__}: {exc}"
            if bool(said) != want or (said and "refused" not in said):
                wrong += 1
                print(f"WRONG {one} {name} {two}: {'not refused' if not said else said[:200]}")
    print(f"{count} combinations, {wrong} wrong")
    for path in sorted(glob.glob(os.path.join(sys.argv[1], "**", "*.grim"), recursive=True)):
        try:
            print(os.path.relpath(path, sys.argv[1]), sign(dict(RcsGrid.load(path).extra)))
        except Exception as exc:
            print(os.path.relpath(path, sys.argv[1]), "not read:", str(exc)[:100])
