"""Score the shipping variants against my reference.  python score.py [results dir]  -> prints tables, writes score.json"""
import sys, json, collections
import numpy as np

R = sys.argv[1] if len(sys.argv) > 1 else "results"
fx = np.load(f"{R}/fixtures.npz"); ref = np.load(f"{R}/ref.npz"); n = len(fx["L"])
TOL, REF_TOL = 1e-8, 1e-11
spread = ref["spread"].max(1); has_ref = spread <= REF_TOL                       # NaN -> False
deg = fx["degree"]; fam = fx["family"]
Lo = np.hypot(*(fx["o1"] - fx["o0"]).T); Ls = np.hypot(*(fx["s1"] - fx["s0"]).T); Lmax = np.maximum(Lo, Ls)


def height():
    """The patch's own selector quantity, recomputed in doubles: max endpoint height of the shorter panel over the longer panel's length."""
    obs_long = Lo >= Ls
    i0 = np.where(obs_long[:, None], fx["o0"], fx["s0"]); i1 = np.where(obs_long[:, None], fx["o1"], fx["s1"])
    a = np.where(obs_long[:, None], fx["s0"], fx["o0"]); b = np.where(obs_long[:, None], fx["s1"], fx["o1"]); t = (i1 - i0) / Lmax[:, None]
    rel = lambda p: abs((p - i0)[:, 1] * t[:, 0] - (p - i0)[:, 0] * t[:, 1]) / Lmax
    return np.maximum(rel(a), rel(b))


def errors(res):
    eS = np.full(n, np.nan); eK = np.full(n, np.nan); eKs = np.full(n, np.nan)
    for i in range(n):
        d = deg[i] + 1; a, b = res[i, :, :d, :d], ref["ref"][i, :, :d, :d]; nS, nK = np.linalg.norm(b[0]), np.linalg.norm(b[1])
        eS[i] = np.linalg.norm(a[0] - b[0]) / nS; dK = np.linalg.norm(a[1] - b[1])
        eK[i] = dK / nK if nK > 0 else (0.0 if dK == 0 else np.inf); eKs[i] = dK / (nS / Lmax[i])      # K error on the S scale
    return eS, eK, eKs


def classify(z):
    st = z["status"]; eS, eK, eKs = errors(z["res"]); out = np.empty(n, object)
    for i in range(n):
        if st[i] == 0: out[i] = "not run"
        elif st[i] == 2: out[i] = "refused"
        elif st[i] == 3: out[i] = "memory"
        elif st[i] == 4: out[i] = "time"
        elif st[i] == 5: out[i] = "error"
        elif not has_ref[i]: out[i] = "no reference"
        elif eS[i] <= TOL and eK[i] <= TOL: out[i] = "correct"
        elif eS[i] <= TOL and eKs[i] <= TOL: out[i] = "correct, small K"
        else: out[i] = "wrong"
    return out, eS, eK, eKs


ORDER = ["correct", "correct, small K", "wrong", "refused", "memory", "time", "error", "no reference", "not run"]
def table(title, labels, by, values):
    print(f"\n{title}"); print("| " + " | ".join(["group", "pairs"] + ORDER) + " |"); print("|" + "---|" * (len(ORDER) + 2))
    for v in values:
        m = by == v; c = collections.Counter(labels[m].tolist()); print("| " + " | ".join([str(v), str(int(m.sum()))] + [str(c.get(o, 0)) for o in ORDER]) + " |")


def main():
    h = height(); cut = 32 * np.finfo(float).eps / 1e-9; summary = {}
    print(f"pairs {n}; with a reference (two levels within {REF_TOL:g}) {int(has_ref.sum())}; selector cutoff {cut:.3e}; selected {int((h < cut).sum())}")
    cls = {}
    for v in ("stock", "patched", "allpair"):
        for kern in ("native", "numpy"):
            try: z = np.load(f"{R}/{v}_{kern}_single.npz")
            except FileNotFoundError: continue
            lab, eS, eK, eKs = classify(z); cls[v, kern] = (lab, eS, eK, eKs, z)
            table(f"{v} / {kern} / single, by family", lab, fam, ["ladder", "random", "codex", "refuse"])
            c = collections.Counter(lab.tolist()); summary[f"{v}_{kern}"] = dict(c)
            ok = np.isin(lab, ["correct", "correct, small K"])
            print(f"worst error among correct: S {np.nanmax(eS[ok]):.2e}  K {np.nanmax(np.where(lab == 'correct', eK, 0)):.2e}; seconds {z['seconds'].sum():.1f} (selected {z['seconds'][h < cut].sum():.1f}, others {z['seconds'][h >= cut].sum():.1f})")
            for i in np.flatnonzero(lab == "wrong"):
                print(f"  WRONG {i} {fam[i]} {fx['shape'][i]} L {fx['L'][i]:g} ratio {fx['ratio'][i]} gap {fx['gap'][i]:g} h {fx['h'][i]:g} tilt {fx['tilt'][i]:g} T {fx['T'][i]:g} ang {fx['angle'][i]} kL {fx['kL'][i]:g} lossy {fx['lossy'][i]} dobs {fx['deriv_obs'][i]} deg {deg[i]} selected {h[i] < cut}: eS {eS[i]:.2e} eK {eK[i]:.2e} eK/S-scale {eKs[i]:.2e} ref spread {spread[i]:.1e}")
    # the selector band, translation, and the counterexample
    for v, kern in cls:
        lab = cls[v, kern][0]
        if kern != "native": continue
        band = np.digitize(h, [1e-10, 1e-7, 5e-6, cut, 1e-5, 1e-3]); names = ["h<1e-10", "1e-10..1e-7", "1e-7..5e-6", "5e-6..cutoff", "cutoff..1e-5", "1e-5..1e-3", ">1e-3"]
        table(f"{v} / native, by relative height (all but refuse)", lab[fam != "refuse"], np.array(names, object)[band][fam != "refuse"], names)
        table(f"{v} / native, by translation |T|/L (ladder and random)", lab[np.isin(fam, ['ladder', 'random'])], fx["T"][np.isin(fam, ['ladder', 'random'])], [0, 1, 1e2, 1e4, 1e6])
        print(f"\n{v} / native, Codex's pair by origin distance (k real/lossy, both conventions)")
        for i in np.flatnonzero(fam == "codex"):
            e = cls[v, kern]; print(f"  |T|/L {fx['T'][i]:9.0f} k {complex(fx['k'][i]):.4g} dobs {fx['deriv_obs'][i]}: {lab[i]}  eS {e[1][i]:.1e} eK {e[2][i]:.1e}  selected {h[i] < cut} (h/L {h[i]:.3e})")
    # identities
    print("\nidentities")
    for kern in ("native", "numpy"):
        if ("stock", kern) in cls and ("patched", kern) in cls:
            a, b = cls["stock", kern][4], cls["patched", kern][4]; un = h >= cut
            same = (a["status"] == b["status"]) & np.all((a["res"] == b["res"]) | (np.isnan(a["res"]) & np.isnan(b["res"])), axis=(1, 2, 3))
            print(f"  patched vs stock, {kern}: unselected pairs {int(un.sum())}, bit-identical {int((same & un).sum())}; selected {int((~un).sum())}, bit-identical {int((same & ~un).sum())}")
            summary[f"unselected_identical_{kern}"] = [int(un.sum()), int((same & un).sum())]
    for v in ("stock", "patched", "allpair"):
        for kern in ("native", "numpy"):
            try: s, b = np.load(f"{R}/{v}_{kern}_single.npz"), np.load(f"{R}/{v}_{kern}_batch.npz")
            except FileNotFoundError: continue
            m = (s["status"] == 1); mb = m & (b["status"] == 1); d = 0.0
            for i in np.flatnonzero(mb):
                q = deg[i] + 1; d = max(d, np.linalg.norm(s["res"][i, :, :q, :q] - b["res"][i, :, :q, :q]) / np.linalg.norm(s["res"][i, 0, :q, :q]) * (1 if True else 0))
            print(f"  {v} {kern}: batch vs single on {int(m.sum())} pairs that returned singly: returned in batch {int(mb.sum())}, batch statuses {np.bincount(b['status'][m], minlength=6).tolist()}, worst difference (S scale, K times L not applied) {d:.2e}")
            summary[f"batch_{v}_{kern}"] = [int(m.sum()), int(mb.sum()), d]
        if (v, "native") in cls and (v, "numpy") in cls:
            a, b = cls[v, "native"][4], cls[v, "numpy"][4]; m = (a["status"] == 1) & (b["status"] == 1); d = 0.0
            for i in np.flatnonzero(m):
                q = deg[i] + 1; d = max(d, np.linalg.norm(a["res"][i, 0, :q, :q] - b["res"][i, 0, :q, :q]) / np.linalg.norm(a["res"][i, 0, :q, :q]))
            print(f"  {v}: native vs NumPy status agreement {int((a['status'] == b['status']).sum())}/{n}; worst S difference {d:.2e}")
    json.dump(summary, open(f"{R}/score.json", "w"), indent=1)


main()
