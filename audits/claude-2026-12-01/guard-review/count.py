"""Count what a job sends to thin_gap_moments.  GRIM_ROOT=<tree> python count.py <out.json> <script.py> <args...>"""
import sys, os, json, time, runpy, threading
sys.path.insert(0, os.path.join(os.environ["GRIM_ROOT"], "tools", "GHOST"))
from ghost_backend.twod.assembly import thin_gap as tg
out = sys.argv[1]; C = dict(calls=0, pairs=0, seconds=0.0, selected=0, frame_seconds=0.0); lock = threading.Lock(); real = tg.thin_gap_moments
def counted(obs, src, *a, **k):
    t0 = time.perf_counter()
    try: return real(obs, src, *a, **k)
    finally:
        with lock: C["calls"] += 1; C["pairs"] += len(obs[0]); C["seconds"] += time.perf_counter() - t0
tg.thin_gap_moments = counted
if hasattr(tg, "_collinear_frames"):
    frames = tg._collinear_frames
    def timed(*a, **k):
        t0 = time.perf_counter(); r = frames(*a, **k)
        with lock: C["frame_seconds"] += time.perf_counter() - t0; C["selected"] += 0 if r is None else int(r[0].sum())
        return r
    tg._collinear_frames = timed
sys.argv = sys.argv[2:]; sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0]))); t0 = time.perf_counter()
try: runpy.run_path(sys.argv[0], run_name="__main__")
finally: C["job_seconds"] = time.perf_counter() - t0; json.dump(C, open(out, "w"), indent=1); print(out, C)
