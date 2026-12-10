"""Cost study driver: each case in a fresh process; complete wall time (spawn to exit) and peak RSS of the child tree.
python q3_cost.py <tree> <geo> <freq> <tag> case[,case...]   case = order:density[:g0]  density = w<N> (per wavelength) | p<N> (per primitive)"""
import sys, subprocess, time, json, resource, os
tree, geo, freq, tag = sys.argv[1:5]
for case in sys.argv[5].split(","):
    parts = case.split(":"); order, dens = parts[0], parts[1]; g0 = "g0" in parts[2:]
    out = f"results/cost/{tag}_p{order}_{dens}" + ("_g0" if g0 else "")
    args = [sys.executable, "run.py", tree, geo, freq, "survey", out, f"basis_order={order}", "enforce_mesh_density=false",
            ("panels_per_wavelength=" if dens[0] == "w" else "panels_per_primitive=") + dens[1:]] + (["mesh_grading=false"] if g0 else [])
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss; t = time.monotonic()
    p = subprocess.run(args, capture_output=True, text=True); wall = time.monotonic() - t
    j = json.load(open(out + ".json")); j["complete_wall_s"] = round(wall, 2); json.dump(j, open(out + ".json", "w"), indent=1)
    print(case, "wall %.1f" % wall, "rss %s MB" % j.get("peak_rss_mb"), "panels", j.get("panels"), "n", max(j.get("lu_sizes") or [0]), j.get("message", "")[:150], flush=True)
