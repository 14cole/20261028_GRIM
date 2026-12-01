"""Pair-by-pair outcome changes between variants (native kernels).  python transitions.py"""
import sys, collections, importlib, io, contextlib
import numpy as np
sys.argv = [sys.argv[0], "results"]
with contextlib.redirect_stdout(io.StringIO()): sc = importlib.import_module("score")
fx = sc.fx; h = sc.height(); cut = 32 * np.finfo(float).eps / 1e-9
lab = {v: sc.classify(np.load(f"results/{v}_native_single.npz")) for v in ("stock", "patched", "allpair")}
simple = lambda a: np.array(["correct" if x.startswith("correct") else "failed to return" if x in ("refused", "memory", "time") else x for x in a], object)
for name, m in (("panels up to half a wavelength (kL 0.3, 3), excluding the refuse family", (fx["kL"] < 10) & (fx["family"] != "refuse")), ("five-wavelength panels (kL 30)", fx["kL"] > 10)):
    print(f"\n## {name}: {int(m.sum())} pairs")
    for v in lab:
        c = collections.Counter(lab[v][0][m].tolist()); print(f"  {v}: " + ", ".join(f"{k} {c[k]}" for k in sc.ORDER if c[k]))
    for a, b in (("stock", "patched"), ("stock", "allpair"), ("patched", "allpair")):
        c = collections.Counter(zip(simple(lab[a][0][m]), simple(lab[b][0][m]))); print(f"  {a} -> {b}: " + "; ".join(f"{x} -> {y}: {n}" for (x, y), n in sorted(c.items()) if x != y) or "none")
print("\n## pairs wrong in any variant")
for i in np.flatnonzero((lab["stock"][0] == "wrong") | (lab["patched"][0] == "wrong") | (lab["allpair"][0] == "wrong")):
    print(f"  {i} {fx['shape'][i]} L {fx['L'][i]:g} gap {fx['gap'][i]:g} h {fx['h'][i]:g} T {fx['T'][i]:g} kL {fx['kL'][i]:g} deg {fx['degree'][i]} selected {h[i] < cut}: " + "; ".join(f"{v} {lab[v][0][i]} (S {lab[v][1][i]:.1e}, K {lab[v][2][i]:.1e})" for v in lab))
print("\n## failures to return in the all-pair control at kL <= 3")
for i in np.flatnonzero((fx["kL"] < 10) & ~np.isin(simple(lab["allpair"][0]), ["correct"])):
    print(f"  {i} {fx['family'][i]} {fx['shape'][i]} L {fx['L'][i]:g} gap {fx['gap'][i]:g} h {fx['h'][i]:g} T {fx['T'][i]:g}: {lab['allpair'][0][i]}")
a, b = np.load("results/stock_native_single.npz"), np.load("results/patched_native_single.npz"); un = h >= cut
same = np.all((a["res"] == b["res"]) | (np.isnan(a["res"]) & np.isnan(b["res"])), axis=(1, 2, 3))
print("\n## unselected pairs: both returned", int((un & (a["status"] == 1) & (b["status"] == 1)).sum()), "of which bit-identical", int((un & same & (a["status"] == 1) & (b["status"] == 1)).sum()))
for i in np.flatnonzero(un & ((a["status"] != b["status"]) | ~same)): print(f"  {i} h/L {h[i]:.3e} kL {fx['kL'][i]:g} stock status {a['status'][i]} patched status {b['status'][i]}")
n1, n2 = np.load("results/allpair_native_single.npz"), np.load("results/allpair_numpy_single.npz"); m = (n1["status"] == 1) & (n2["status"] == 1)
d = np.nanmax(abs(n1["res"][m] - n2["res"][m]).reshape(m.sum(), -1), axis=1) / np.nanmax(abs(n1["res"][m, 0]).reshape(m.sum(), -1), axis=1)
print(f"\n## native vs NumPy kernels, all-pair, {int(m.sum())} pairs returned by both: worst difference {d.max():.2e}, bit-identical {int((d == 0).sum())}; status agree on {int((n1['status'] == n2['status'])[n2['status'] != 0].sum())} of {int((n2['status'] != 0).sum())}")
