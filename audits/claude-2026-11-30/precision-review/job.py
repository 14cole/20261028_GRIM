"""One publication attempt in a fresh process.
  GRIM_ROOT=<checkout> python job.py <route S|A|B> <fixture> <encoding> <target> <out_prefix> [layers]
encoding: w<N> (N points per wavelength) or c<N> (N elements on every submitted edge)."""
import json, sys, time
t0 = time.perf_counter()
import numpy as np
import fx, routes

route, name, enc, target, prefix = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
layers = int(sys.argv[6]) if len(sys.argv) > 6 else 0
A = np.arange(0.0, 360.0, 2.0)
text = fx.text(name, density=int(enc[1:]), layers=layers) if enc[0] == "w" else fx.text(name, count=int(enc[1:]), layers=layers)
report = dict(route=route, fixture=name, encoding=enc, target=target, layers=layers)
pairs = []
try:
    fields, info, pairs = routes.run(route, text, fx.FIXTURES[name][0], A, target)
    np.savez_compressed(prefix + ".npz", angles_deg=A, **fields)
    report.update(published=True, **info)
except Exception as exc:
    report.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:500])
report.update(wall_s=round(time.perf_counter() - t0, 3),
              peak_rss_mib=round([int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM")][0] / 1024, 1))
open(prefix + ".geo", "w").write(text)
json.dump(report, open(prefix + ".json", "w"), indent=1, default=str)
print(route, name, enc, target, "published" if report["published"] else "REFUSED: " + report["refusal"][:120], report["wall_s"], report["peak_rss_mib"])
