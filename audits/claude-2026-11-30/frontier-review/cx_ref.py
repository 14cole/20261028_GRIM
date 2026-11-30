"""Independent Nystrom references for Codex's own `twin` and `square` conductor cases (geometry copied from the
`vertices` function of their localcorner/experiment.py).  python cx_ref.py <order> <depth>"""
import sys, json, time
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "methods-survey"), str(Path(__file__).resolve().parents[1] / "precision-review")]
import fx, nystrom_pec
o, d = int(sys.argv[1]), int(sys.argv[2]); A = np.arange(0.0, 360.0, 2.0); out = Path("results/cxref"); out.mkdir(parents=True, exist_ok=True)
shift = np.array([.0172, -.0091])
twin = [np.array([[0, 0], [.034, 0], [.034, .012], [0, .012]]) + shift, np.array([[.004, .0124], [.044, .0124], [.044, .026], [.004, .026]]) + shift]
square = [np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]]) * .04 + shift]
fstar = 299792458 * 2 ** .5 / (2 * .04) * 1e-9
for tag, polys, ghz in [("twin5", twin, 5.0)] + [(f"square_{off:g}", square, fstar * (1 + off)) for off in (0., 1e-4, .01)]:
    t = time.perf_counter(); b = nystrom_pec.Bodies(polys, ghz, o, d, 0.5)
    f = {"TM": b.solve("TM", A, "cfie")[0], "TE": b.solve("TE", A, "chief")[0]}
    if tag.startswith("square"): f["TE_plain"] = b.solve("TE", A, "plain")[0]; f["TM_plain"] = b.solve("TM", A, "plain")[0]
    np.savez(out / f"{tag}_{o}_{d}.npz", **f); print(tag, ghz, len(b.z), "%.1f s" % (time.perf_counter() - t), flush=True)
