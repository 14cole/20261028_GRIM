"""Score pair runs.  python score2.py   -> prints; needs results/ from run_pairs.sh and ../guard-review/results"""
import collections
import numpy as np
G = "../guard-review/results"; R = "results"; TOL = 1e-8
SETS = {"old": (f"{G}/fixtures.npz", f"{G}/ref.npz"), "new": (f"{R}/fixtures2.npz", f"{R}/ref2.npz")}
ORDER = ["correct", "correct, small K", "wrong", "refused", "memory", "time", "error", "no reference", "not run"]


def classify(fx, ref, z):
    n = len(fx["L"]); lab = np.empty(n, object); eS = np.full(n, np.nan); eK = np.full(n, np.nan); eKs = np.full(n, np.nan)
    Lmax = np.maximum(np.hypot(*(fx["o1"] - fx["o0"]).T), np.hypot(*(fx["s1"] - fx["s0"]).T)); has = ref["spread"].max(1) <= 1e-11
    for i in range(n):
        d = fx["degree"][i] + 1; a, b = z["res"][i, :, :d, :d], ref["ref"][i, :, :d, :d]; nS, nK = np.linalg.norm(b[0]), np.linalg.norm(b[1]); dK = np.linalg.norm(a[1] - b[1])
        eS[i] = np.linalg.norm(a[0] - b[0]) / nS if nS > 0 else np.nan; eK[i] = dK / nK if nK > 0 else (0.0 if dK == 0 else np.inf); eKs[i] = dK * Lmax[i] / nS if nS > 0 else np.nan
        st = z["status"][i]
        lab[i] = {0: "not run", 2: "refused", 3: "memory", 4: "time", 5: "error"}.get(st) or ("no reference" if not has[i] else "correct" if eS[i] <= TOL and eK[i] <= TOL
                                                                                           else "correct, small K" if eS[i] <= TOL and eKs[i] <= TOL else "wrong")
    return lab, eS, eK, eKs


def near_contact(fx):
    return ((fx["shape"] == "face") & (fx["h"] <= 1e-9)) | (fx["family"] == "refuse")


def show(title, lab, m):
    c = collections.Counter(lab[m].tolist()); print(f"  {title}: {int(m.sum())} pairs: " + ", ".join(f"{k} {c[k]}" for k in ORDER if c[k]))


for name, (fxp, refp) in SETS.items():
    fx = np.load(fxp); ref = np.load(refp); kl = np.array([float(max(np.linalg.norm(fx["o1"][i] - fx["o0"][i]), np.linalg.norm(fx["s1"][i] - fx["s0"][i]))) * abs(complex(fx["k"][i])) for i in range(len(fx["L"]))]); inr = kl <= 3.0; nc = near_contact(fx)
    print(f"\n== {name} set: {len(kl)} pairs, in range {int(inr.sum())}, over the limit {int((~inr).sum())}, reference converged {int((ref['spread'].max(1) <= 1e-11).sum())}")
    runs = {}
    for tag in (f"{name}_pr11_native", f"{name}_pr11_numpy", f"{name}_main_native"):
        try: z = np.load(f"{R}/{tag}_single.npz")
        except FileNotFoundError:
            if tag == "old_main_native": z = np.load(f"{G}/stock_native_single.npz")
            else: continue
        lab, eS, eK, eKs = classify(fx, ref, z); runs[tag] = (lab, z); ran = z["status"] != 0
        print(f" {tag} (seconds {z['seconds'].sum():.0f})")
        show("in range, not near contact", lab, inr & ~nc & ran); show("in range, near contact", lab, inr & nc & ran); show("over the limit", lab, ~inr & ran)
        ok = np.isin(lab, ["correct", "correct, small K"]) & inr
        if ok.any(): print(f"  worst in-range error among correct: S {np.nanmax(eS[ok]):.2e}, K {np.nanmax(np.where(lab == 'correct', eK, 0)[ok]):.2e}; small-K blocks worst K on S scale {np.nanmax(np.where(lab == 'correct, small K', eKs, 0)[ok]):.2e}")
        over = ~inr & ran
        if over.any(): print(f"  over the limit: slowest call {z['seconds'][over].max():.2f} s")
        for i in np.flatnonzero(inr & ran & ~nc & ~np.isin(lab, ["correct", "correct, small K"]))[:40 if "pr11" in tag else 0]:
            print(f"   NOT CORRECT {i} {fx['family'][i]} {fx['shape'][i]} L {fx['L'][i]:g} ratio {fx['ratio'][i]} gap {fx['gap'][i]:g} h {fx['h'][i]:g} T {fx['T'][i]:g} kL {kl[i]:.6g} k {complex(fx['k'][i]):.4g} deg {fx['degree'][i]}: {lab[i]} eS {eS[i]:.1e} eK {eK[i]:.1e} eKs {eKs[i]:.1e} ref spread {ref['spread'][i].max():.1e}")
        if "pr11" in tag:
            for key, vals in (("lossy", np.unique(fx["lossy"])), ("T", np.unique(fx["T"]))):
                for v in vals: show(f"in range, {key} = {v:g}", lab, inr & ~nc & ran & (fx[key] == v))
        try:
            b = np.load(f"{R}/{tag}_batch.npz"); m = (z["status"] == 1) & (b["status"] == 1); d = 0.0
            for i in np.flatnonzero(m):
                q = fx["degree"][i] + 1; d = max(d, np.abs(z["res"][i, :, :q, :q] - b["res"][i, :, :q, :q]).max() / np.abs(z["res"][i, 0, :q, :q]).max())
            print(f"  batch vs single: {int((z['status'] == 1).sum())} returned singly, {int(m.sum())} returned in batch, worst difference {d:.1e}")
        except FileNotFoundError: pass
    a, b = runs.get(f"{name}_pr11_native"), runs.get(f"{name}_pr11_numpy")
    if a and b:
        m = (a[1]["status"] == 1) & (b[1]["status"] == 1); same = np.array([np.array_equal(a[1]["res"][i], b[1]["res"][i], equal_nan=True) for i in np.flatnonzero(m)])
        print(f" native vs NumPy: both returned {int(m.sum())}, bit-identical {int(same.sum())}; status agrees on {int((a[1]['status'] == b[1]['status'])[b[1]['status'] != 0].sum())} of {int((b[1]['status'] != 0).sum())}")
    a, b = runs.get(f"{name}_main_native"), runs.get(f"{name}_pr11_native")
    if a and b:
        good = lambda l: np.isin(l, ["correct", "correct, small K"]); m = (a[1]["status"] != 0) & inr
        print(f" main -> pr11, in range: correct in both {int((good(a[0]) & good(b[0]) & m).sum())}; main correct, pr11 not {int((good(a[0]) & ~good(b[0]) & m).sum())}; main not, pr11 correct {int((~good(a[0]) & good(b[0]) & m).sum())}; neither {int((~good(a[0]) & ~good(b[0]) & m).sum())}")
        m = ~inr & (a[1]["status"] != 0); c = collections.Counter(a[0][m].tolist()); print(f" main over the limit: " + ", ".join(f"{k} {c[k]}" for k in ORDER if c[k]))
