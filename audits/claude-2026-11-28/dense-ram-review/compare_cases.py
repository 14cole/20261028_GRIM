"""python compare_cases.py   -- every case: main vs first commit vs candidate, all saved arrays bit for bit"""
import glob, json, os
import numpy as np
out = {}
for f in sorted(glob.glob("results/cases/*_main.json")):
    case = os.path.basename(f)[:-len("_main.json")]
    j = {t: json.load(open(f.replace("_main", "_" + t))) for t in ("main", "first", "cand")}
    row = dict(outcome={t: j[t]["outcome"][:60] for t in j}, backend=j["main"].get("linear_backend"), unknowns=j["main"].get("unknowns"),
               rhs_batches=j["main"].get("rhs_batches"), max_rhs_columns=j["main"].get("max_rhs_columns"),
               peak_rss_mib={t: j[t]["peak_rss_mib"] for t in j}, solve_wall_s={t: j[t].get("solve_wall_s") for t in j})
    if all(v["outcome"] == "solved" for v in j.values()):
        a = {t: np.load(f.replace("_main.json", "_" + t + ".npz")) for t in j}
        names = a["main"].files
        row.update(arrays=len(names), values=int(sum(a["main"][k].size for k in names)),
                   grim_arrays=sum(k.startswith("grim") for k in names),
                   complex_grim_values=int(sum(a["main"][k].size for k in names if "amp_real" in k and k.startswith("grim"))),
                   identical={t: bool(a[t].files == names and all(np.array_equal(a["main"][k], a[t][k], equal_nan=True) for k in names)) for t in ("first", "cand")},
                   negative_zero_differences={t: int(sum(int(np.sum(np.signbit(a["main"][k]) != np.signbit(a[t][k]))) for k in names if a[t][k].dtype.kind == "f")) for t in ("first", "cand")})
    out[case] = row
    print(case.ljust(22), row["backend"], row["unknowns"], "batches", row["rhs_batches"], row["max_rhs_columns"], "arrays", row.get("arrays"), "values", row.get("values"),
          "identical", row.get("identical"), "signbits", row.get("negative_zero_differences"), "rss", row["peak_rss_mib"])
json.dump(out, open("results/cases_comparison.json", "w"), indent=1)
print("total values", sum(r.get("values", 0) for r in out.values()), "complex grim", sum(r.get("complex_grim_values", 0) for r in out.values()),
      "all identical", all(all(r.get("identical", {"x": False}).values()) for r in out.values()))
