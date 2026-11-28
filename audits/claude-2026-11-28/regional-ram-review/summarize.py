"""Summarize run_pairs output: python summarize.py results/farm24 results/farm64"""
import glob, json, os, statistics as st, sys
import numpy as np
out = {}
for d in sys.argv[1:]:
    for backend in ("compressed", "dense"):
        files = sorted(glob.glob(f"{d}/{backend}_*_*.json"), key=lambda f: int(os.path.basename(f).split("_")[1]))
        if not files: continue
        runs = [json.load(open(f)) for f in files]
        ref = np.load(files[0].replace(".json", ".npz"))
        identical = all(all(np.array_equal(ref[k], np.load(f.replace(".json", ".npz"))[k]) for k in ref.files) for f in files)
        row = dict(order=[r["tree"] for r in runs], linear_backend=runs[0]["linear_backend"], panels=runs[0]["panels"],
                   unknowns=runs[0]["unknowns"], angles=runs[0]["angles"], numeric_columns=len(ref.files),
                   all_runs_bit_identical=identical, largest_residual=max(r["residual_norm_max"] for r in runs))
        for t in ("main", "cand"):
            sel = [r for r in runs if r["tree"] == t]
            row[t] = dict(peak_rss_mib=[r["peak_rss_mib"] for r in sel], median_peak_rss_mib=st.median(r["peak_rss_mib"] for r in sel),
                          wall_s=[r["wall_s"] for r in sel], median_wall_s=st.median(r["wall_s"] for r in sel),
                          largest_child_peak_rss_mib=[r["largest_child_peak_rss_mib"] for r in sel],
                          plan={p["polarization"]: dict(requests=p["requests"], slots=p["membership_slots"], objects=p["distinct_membership_objects"],
                                                         entries=p["membership_entries"], stored_entries=p["entries_in_distinct_objects"]) for p in sel[0]["plans"]})
        row["median_peak_saving_mib"] = round(row["main"]["median_peak_rss_mib"] - row["cand"]["median_peak_rss_mib"], 2)
        row["median_peak_saving_percent"] = round(100 * row["median_peak_saving_mib"] / row["main"]["median_peak_rss_mib"], 2)
        row["median_wall_change_percent"] = round(100 * (row["cand"]["median_wall_s"] / row["main"]["median_wall_s"] - 1), 2)
        out[f"{os.path.basename(d)}_{backend}"] = row
        print(os.path.basename(d), backend, row["linear_backend"], row["unknowns"], "identical", identical,
              "\n   main rss", row["main"]["peak_rss_mib"], "\n   cand rss", row["cand"]["peak_rss_mib"], "saving", row["median_peak_saving_mib"], "MiB", row["median_peak_saving_percent"], "%",
              "\n   main s", row["main"]["wall_s"], "\n   cand s", row["cand"]["wall_s"], row["median_wall_change_percent"], "%",
              "\n   stored entries TE main/cand", row["main"]["plan"]["TE"]["stored_entries"], row["cand"]["plan"]["TE"]["stored_entries"])
json.dump(out, open("results/summary.json", "w"), indent=1)
