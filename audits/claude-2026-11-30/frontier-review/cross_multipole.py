"""Independent mesh reference for one of Codex's own separated-body inputs (conductor + dielectric polygon) and scoring of
their archived raw fields.  python cross_multipole.py <their .geo> <case> <GHz> <archive proxy/results> <out.json>
The reference is the shipping solver at fixed third order on my own graded mesh at two refinements (single code, stated)."""
import sys, json
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "precision-review"), str(Path(__file__).resolve().parents[2] / "claude-2026-11-29/discretization-study")]
import fx, mixed
from fx import methods
geo, case, ghz, arch, out = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
A = np.arange(0.0, 360.0, 2.0); L = geo.read_text().splitlines(); cut = next(i for i, s in enumerate(L) if s.lower().startswith("ibcs")); tail = L[cut:]
eps_mu = [list(map(float, s.split()[1:])) for s in tail if s and s[0].isdigit()]
lam = 299792458.0 / (ghz * 1e9) / max([1.0] + [abs(np.sqrt(complex(e, ei) * complex(m, mi))) for e, ei, m, mi in eps_mu])
def text(div, layers):
    o = []
    for s in L[:cut]:
        v = s.split()
        if len(v) == 4 and not s.startswith(("Seg", "prop", "Title")):
            p, q = np.array(v[:2], float), np.array(v[2:], float); t = mixed.breaks(float(np.linalg.norm(q - p)), layers, 0.5, lam / div)
            o += [" ".join(f"{x:.17g}" for x in (*(p + a * (q - p)), *(p + b * (q - p)))) for a, b in zip(t[:-1], t[1:])]
        elif s.startswith("properties:"): v[2] = "1"; o.append(" ".join(v))
        else: o.append(s)
    return "\n".join(o + ["IBCS_Resistances:", "", "Dielectrics:"] + [s for s in tail if s and s[0].isdigit()]) + "\n"
ref = {}
for name, (div, layers) in (("a", (5, 8)), ("b", (8, 12))):
    r = methods.ghost(text(div, layers), ghz, A, threads=2, factorization="dense", basis_order=3); ref[name] = r; print(name, r["info"]["unknowns"], flush=True)
err = lambda a, b: float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
res = dict(reference_spread={p: err(ref["a"][p], ref["b"][p]) for p in ("TE", "TM")}, archived={})
np.savez(out[:-5] + "_ref.npz", TE=ref["b"]["TE"], TM=ref["b"]["TM"])
for f in sorted(arch.glob(f"{case}-{ghz:g}-*.npz")):
    z = np.load(f)
    if "TE" in z.files: res["archived"][f.stem] = {p: err(z[p], ref["b"][p]) for p in ("TE", "TM")}
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=0))
