import sys, json, numpy as np
from score import *
FX = {"f1": (0.040, 0.030, 3.0 - 0.2j), "f1b": (0.040, 0, 2.5 - 0.1j)}
ins, circ = np.sqrt(M * np.sin(2 * np.pi / M) / (2 * np.pi)), np.sqrt(M * np.sin(2 * np.pi / M) / (2 * np.pi)) / np.cos(np.pi / M)
rows = []
for fx, (b, a, eps) in FX.items():
    for fi, f in enumerate((3.0, 5.0)):
        for order in (1, 2, 3):
            d = np.load(f"results/{fx}_p{order}.npz"); meta = json.load(open(f"results/{fx}_p{order}.json"))
            for pol in ("VV", "HH"):
                R = analytic(POL[pol], f, b, a, eps); F = d[pol][fi]
                ugeo = max(epeak(analytic(POL[pol], f, b, a, eps, s), R) for s in (ins, circ))
                c = controls(F, R)
                rows.append(dict(fixture=fx, f=f, order=order, pol=pol, degree=meta["degree"], lu=max(meta["lu_sizes"]), E_peak=epeak(F, R), E_rms=erms(F, R), u_geo=ugeo,
                                 bar=max(2e-3, 3 * ugeo), recip=reciprocity(F), **c))
for r in rows:
    r["pass"] = bool(r["E_peak"] <= r["bar"] and r["recip"] <= 2 * r["bar"] and min(r["swapped"], r["sorted_receivers"], r["conjugate"]) >= 10 * r["bar"])
    print("{fixture:4s} {f:3.0f} P{order} {pol} deg={degree} n={lu:5d} E_peak={E_peak:.2e} rms={E_rms:.2e} u_geo={u_geo:.1e} recip={recip:.1e} swap={swapped:.2f} sort={sorted_receivers:.2f} conj={conjugate:.2f} {pass}".format(**r))
json.dump(rows, open("results/q1_analytic.json", "w"), indent=1)
