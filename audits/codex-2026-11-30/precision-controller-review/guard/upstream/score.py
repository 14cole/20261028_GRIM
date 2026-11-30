"""Score every publication attempt.  GRIM_ROOT=<0ebf027> python score.py"""
import glob, json, os
import numpy as np
import fx
from fx import methods, STUDY

OLD = {"wedge": STUDY / "results/ref/wedge_2.5.npz", "gap": STUDY / "results/ref/gap_2.5.npz", "mixed15": STUDY / "results/mixed_ref/mixed_x1_15.npz",
       "mixed25": STUDY / "results/mixed_ref/mixed_x1_2.5.npz"}
OLD_UNC = {"wedge": {"TE": 1.1e-6, "TM": 5.2e-7}, "gap": {"TE": 1.9e-6, "TM": 3.8e-6}, "mixed15": {"TE": 1.3e-5, "TM": 2.8e-6},
           "mixed25": {"TE": 4.4e-6, "TM": 1.9e-6}}


def reference(name):
    if name in OLD:
        z = np.load(OLD[name]); step = len(z["angles_deg"]) // 180
        return {p: z["ref_" + p][::step] for p in ("TE", "TM")}, OLD_UNC[name]
    z = np.load(f"results/ref/{name}.npz"); return {p: z["ref_" + p] for p in ("TE", "TM")}, json.load(open(f"results/ref/{name}.json"))["uncertainty"]


def main():
    rows = []
    for folder in ("policy", "grading"):
        for f in sorted(glob.glob(f"results/{folder}/*.json")):
            r = json.load(open(f)); ref, unc = reference(r["fixture"]); t = r["target"]
            row = dict(study=folder, route=r["route"], fixture=r["fixture"], encoding=r["encoding"], target=t, layers=r.get("layers", 0), wall_s=r["wall_s"], peak_rss_mib=r["peak_rss_mib"],
                       published=r["published"], refusal=r.get("refusal"), degree=r.get("published_degree"), unknowns=r.get("published_unknowns"), hp_used=r.get("hp_used"),
                       solves=len(r.get("solves") or []) + 0, pairs=r.get("pairs"), reference_uncertainty=unc, reference_admissible=max(unc.values()) <= 0.2 * t)
            if r["published"]:
                z = np.load(f[:-5] + ".npz"); e = {p: methods.rel(z[p], ref[p]) for p in ("TE", "TM")}; row["error"] = e
                verdict = {}
                for p in e:
                    verdict[p] = "wrong" if e[p] - unc[p] > t else "correct" if e[p] + unc[p] <= t else "undecided"
                row["by_polarization"] = verdict
                row["outcome"] = "wrong" if "wrong" in verdict.values() else "undecided" if "undecided" in verdict.values() else "correct"
                row["reported_change"] = max(max(q["change"].values()) for q in r["pairs"]) if r.get("pairs") else None
                row["last_change"] = r["pairs"][-1]["change"] if r.get("pairs") else None
            else:
                row["outcome"] = "refused"
            rows.append(row)
    json.dump(rows, open("results/scored.json", "w"), indent=1, default=str)
    for r in rows:
        e = r.get("error"); c = r.get("last_change")
        print("%-8s %s %-10s %-4s %g L%-2d %-9s P%s unk %-5s err %-17s chg %-17s %6.2f s %6.0f MiB %s" % (r["study"], r["route"], r["fixture"], r["encoding"], r["target"], r["layers"], r["outcome"],
              r["degree"], r["unknowns"], ("%.1e/%.1e" % (e["TE"], e["TM"])) if e else "-", ("%.1e/%.1e" % (c["TE"], c["TM"])) if c else "-", r["wall_s"], r["peak_rss_mib"], (r["refusal"] or "")[:90]))


if __name__ == "__main__":
    main()
