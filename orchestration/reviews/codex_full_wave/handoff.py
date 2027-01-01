"""handoff.py: the tables of Codex's handoff from its saved fields, and GRIM's own "Full wave" by the same rule.

handoff.py            (from a clone that has fetched origin/codex/full-wave-solver; needs NumPy only)

The rule: a look is one direction in one polarization. At or above -40 dBsm in the comparison it is missed if it is more than
3 dB off. Below, it is missed if the solver says -40 dBsm or more. ``full_wave/`` holds the fields of "Full wave" as in
``main`` since UPD-279, made for the reviews of UPD-278 and 279.
"""
import io
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GOAL = os.path.join(HERE, "..", "accuracy_goal")
CODEX = "a1811dae6320b2eb417298e8dfd7bee7c9331fcb:tools/FULL_WAVE/results/vehicle_"


def codex(name):
    data = subprocess.run(["git", "show", CODEX + name + ".npz"], cwd=HERE, check=True, capture_output=True).stdout
    return np.load(io.BytesIO(data), allow_pickle=False)


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def missed(a, b):
    return np.where(b >= -40, np.abs(a - b) > 3, a >= -40)


def told(a, b):
    up, off = b >= -40, np.abs(a - b)
    return (f"{missed(a, b).sum():3} missed, {100 - 100 * (off[up] > 3).mean():6.2f}% within 3 dB, {100 * (off[up] <= 1).mean():5.1f}% "
            f"within 1 dB, most {off[up].max():4.1f} dB")


if __name__ == "__main__":
    normal, fine, large, layer = (codex(n) for n in ("review", "fine", "pairs", "layer"))
    cases = [(v, "pec", g) for v in ("canards", "codex", "cruciform", "cruise") for g in ("1.5", "3")]
    cases += [(v, s, "1.5") for v in ("canards", "cruise") for s in ("body", "all")]
    found = []
    for v, s, g in cases:
        bare = s == "pec"
        ref = np.load(os.path.join(GOAL, "references" if bare else "references_coated", f"{v}_{g}.npz" if bare else f"{v}_{s}_{g}.npz"))
        own = np.load(os.path.join(HERE, "full_wave", f"{v}_{g}.npz" if bare else f"{v}_{s}_{g}.npz"))
        ref, own = level(ref["F"]), level(own["F"])
        first, last = level(normal[f"{v}-{s}-{g}"][:, :2]), level(fine[f"fine-{v}-{s}-{g}"][:, :2])
        found.append((own, first, last, ref))
        print(f"== {v}, {'bare' if bare else 'coated ' + s}, {g} GHz")
        for name, field in (("Full wave", own), ("Codex, normal meshes", first), ("Codex, fine meshes", last)):
            print(f"   {name:21} {told(field, ref)}")
    for name, some in (("bare", found[:8]), ("coated", found[8:]), ("all", found)):
        own, first, last, ref = (np.concatenate(each) for each in zip(*some))
        print(f"== {name}, {ref.size:,} looks")
        for what, field in (("Full wave", own), ("Codex, normal meshes", first), ("Codex, fine meshes", last)):
            print(f"   {what:21} {told(field, ref)}")
    off = missed(own, ref)
    print(f"Full wave misses {off.sum()}. On {(off & ~missed(last, ref)).sum()} of them Codex's fine meshes agree with our reference.")
    print("== each large run on two meshes, the coarse one against the finer one, VV and HH")
    for key, where in [(f"seven-{s}-{g}", large) for s in ("pec", "all") for g in (3, 6, 10)] + [("layer-3", layer)]:
        a, b = (level(where[f"{key}-{grid}"][:, :2]) for grid in "AB")
        strong = b >= -30
        print(f"   {key:13} {told(a, b)}; of {strong.sum():,} looks at -30 dBsm or more {missed(a, b)[strong].sum()} missed")
