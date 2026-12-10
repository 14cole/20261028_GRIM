import json, numpy as np
from score import *
L = lambda n: np.load(f"results/{n}.npz")
ref, r80, b20 = L("fin_base_p1_160"), L("fin_base_p1_080"), L("fin_base_p1_020")
mono = L("fin_mono_auto"); FR = (6, 8, 10); out = []
for fi, f in enumerate(FR):
    for pol in ("VV", "HH"):
        R = ref[pol][fi]; u = epeak(r80[pol][fi], R)
        # Richardson-style refinement of the reference uncertainty: 40->80->160 would need a third level; use 80 vs 160 as the bound.
        row = dict(f=f, pol=pol, u_ref=u, bar=max(3e-3, 3 * u))
        for name in ("fin_base_p1_020", "fin_p1_020", "fin_p2_020", "fin_p3_020", "fin_p2_geoN"):
            F = L(name)[pol][fi]; row[name] = epeak(F, R); row[name + "_recip"] = reciprocity(F)
        row["A6_p1_vs_baseline"] = epeak(L("fin_p1_020")[pol][fi], b20[pol][fi])
        row["geoN_vs_ppw20"] = epeak(L("fin_p2_geoN")[pol][fi], L("fin_p2_020")[pol][fi])
        row["p2_vs_p3"] = epeak(L("fin_p2_020")[pol][fi], L("fin_p3_020")[pol][fi])
        diag = lambda A: A[np.arange(len(INC)), SH_O]
        M_ = mono[pol][fi]
        for name in ("fin_p2_020", "fin_p3_020", "fin_base_p1_160"):
            row["diag_" + name] = float(np.max(np.abs(diag(L(name)[pol][fi]) - M_)) / np.max(np.abs(M_)))
        c = controls(L("fin_p2_020")[pol][fi], R); row.update(sorted_ctl=c["sorted_receivers"], conj_ctl=c["conjugate"])
        out.append(row)
        print(f"{f:2d} {pol} u_ref={u:.1e} | P1b20 {row['fin_base_p1_020']:.1e} P1 {row['fin_p1_020']:.1e} P2 {row['fin_p2_020']:.1e} P3 {row['fin_p3_020']:.1e} | P2vsP3 {row['p2_vs_p3']:.1e} | A6 {row['A6_p1_vs_baseline']:.1e} geoN {row['geoN_vs_ppw20']:.1e} | diag P2 {row['diag_fin_p2_020']:.1e} P3 {row['diag_fin_p3_020']:.1e} ref {row['diag_fin_base_p1_160']:.1e} | recip P2 {row['fin_p2_020_recip']:.1e} P3 {row['fin_p3_020_recip']:.1e} | ctl {row['sorted_ctl']:.2f} {row['conj_ctl']:.2f}")
json.dump(out, open("results/q1_fin.json", "w"), indent=1)
