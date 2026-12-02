"""Fresh baseline/candidate comparisons on one runner per case, with local-only fields."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
import psutil


HERE = Path(__file__).resolve().parent
GIB = 1024**3


def apply_claude_patch(candidate, review):
    # Claude's single hunk spans the entire file. Compare its original content first
    # and preserve platform newlines when installing the complete reviewed result.
    patch = (review/"thin-strip-reuse.patch").read_text().splitlines()
    i = next(i for i, line in enumerate(patch) if line.startswith("@@ "))
    hunk = patch[i+1:]
    assert all(line[0] in " +-" for line in hunk)
    original = "\n".join(line[1:] for line in hunk if line[0] in " -") + "\n"
    modified = "\n".join(line[1:] for line in hunk if line[0] in " +") + "\n"
    path = candidate/"tools/GHOST/ghost_backend/compressed/coefficients.py"
    assert path.read_text() == original
    path.write_text(modified)


def fields_error(path, reference):
    errors = {}
    with np.load(path, allow_pickle=False) as data, np.load(reference, allow_pickle=False) as ref:
        for channel in ("TE", "TM"):
            a, b = data[channel].reshape(-1), ref[channel].reshape(-1)
            assert a.shape == b.shape == (180,) and np.isfinite(a).all() and np.isfinite(b).all()
            errors[channel] = float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
    return errors


def terminate_tree(process):
    try:
        descendants = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        descendants = []
    for worker in reversed(descendants):
        try:
            worker.kill()
        except psutil.NoSuchProcess:
            pass
    process.kill()
    process.wait()


def measured(root, geometry, label, mode, area, timeout, extra=()):
    prefix = area / label
    start = time.perf_counter()
    process = subprocess.Popen([sys.executable, str(HERE/"solve.py"), str(root), str(geometry), mode, str(prefix), *extra])
    root_process = psutil.Process(process.pid)
    peak_rss = peak_private = peak_threads = 0
    max_processes = max_active_threads = 0
    cpu = {}
    previous = {}
    hit_cap = False
    while process.poll() is None:
        live_threads = rss = private = 0
        observed = {}
        try:
            members = [root_process] + root_process.children(recursive=True)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            members = []
        for member in members:
            try:
                with member.oneshot():
                    mem = member.memory_info()
                    rss += mem.rss
                    if os.name == "nt":
                        private += mem.private
                    live_threads += member.num_threads()
                    times = member.cpu_times()
                    cpu[member.pid] = times.user + times.system
                    for thread in member.threads():
                        observed[(member.pid, thread.id)] = thread.user_time + thread.system_time
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        max_processes = max(max_processes, len(members))
        max_active_threads = max(max_active_threads, sum(
            (value - previous[key]) >= 0.031 for key, value in observed.items() if key in previous
        ))
        previous = observed
        peak_rss, peak_private = max(peak_rss, rss), max(peak_private, private)
        peak_threads = max(peak_threads, live_threads)
        if time.perf_counter() - start > timeout:
            terminate_tree(process)
            hit_cap = True
            break
        time.sleep(0.4)
    wall = time.perf_counter() - start
    metrics = dict(label=label, fresh_wall_s=round(wall, 3), peak_tree_rss_gib=peak_rss/GIB,
                   peak_tree_private_gib=peak_private/GIB if os.name == "nt" else None, peak_tree_threads=peak_threads,
                   max_threads_using_31ms_cpu_per_400ms=max_active_threads, peak_processes=max_processes,
                   sampled_cpu_seconds=sum(cpu.values()), timed_out=hit_cap)
    print("MEASUREMENT", json.dumps(metrics, sort_keys=True), flush=True)
    if hit_cap:
        return None
    assert process.returncode == 0, (label, process.returncode)
    facts = json.loads(prefix.with_suffix(".json").read_text())
    print("SOLVER", label, json.dumps(facts, sort_keys=True), flush=True)
    return prefix.with_suffix(".npz")


def main():
    ap = argparse.ArgumentParser()
    for name in ("stock", "candidate", "review"):
        ap.add_argument("--"+name, type=Path, required=True)
    ap.add_argument("--case", choices=("public-6000", "weaker-6000", "weaker-1500"), required=True)
    ap.add_argument("--apply-prototype", action="store_true")
    args = ap.parse_args()
    if args.apply_prototype:
        apply_claude_patch(args.candidate, args.review)
    vm = psutil.virtual_memory()
    print("HOST", json.dumps(dict(logical=psutil.cpu_count(), physical=psutil.cpu_count(logical=False),
          affinity=psutil.Process().cpu_affinity(), total_ram_gib=vm.total/GIB, available_gib=vm.available/GIB)),
          flush=True)
    with tempfile.TemporaryDirectory(prefix="ghost-windows-bench-", dir=os.environ.get("RUNNER_TEMP")) as temp:
        area = Path(temp)
        n = int(args.case.split("-")[1])
        geo = area / "fixture.geo"
        # Use the submitted points verbatim on both OSes; sin/cos rounding can vary.
        shutil.copyfile(args.review/f"results/thin{n}.geo", geo)
        if args.case.startswith("weaker"):
            # Reduce electric and magnetic susceptibility by one half without changing any point.
            source = geo.read_text()
            assert source.count("2 4.0 -0.3 1.5 -0.2") == 1
            geo.write_text(source.replace("2 4.0 -0.3 1.5 -0.2", "2 2.5 -0.15 1.25 -0.1"))
        reference = measured(args.stock, geo, "stock-dense", "dense", area, 650 if n < 2000 else 1100)
        assert reference is not None, "Dense numerical reference did not finish"
        def compare(label, out, ref):
            err = fields_error(out, ref)
            print("FIELD_ERRORS", label, json.dumps(err), flush=True)
            assert max(err.values()) <= 1e-8, err
        if args.case.startswith("public"):
            compare("Windows-Dense-to-Claude-Linux-Dense", reference, args.review/"results/s_thin6000_dense.npz")
        candidate = measured(args.candidate, geo, "candidate-tile",
                             "compressed" if n < 2000 else "automatic", area, 900 if n < 2000 else 2200)
        if candidate is not None:
            compare("candidate-to-same-Windows-Dense", candidate, reference)
            if args.case.startswith("public"):
                compare("candidate-to-Claude-Linux-Compressed", candidate, args.review/"results/s_thin6000_automatic_fix.npz")
        if n < 2000:
            stock = measured(args.stock, geo, "stock-tile", "compressed", area, 1250)
            if stock is not None:
                compare("stock-to-same-Windows-Dense", stock, reference)
                if candidate is not None:
                    compare("candidate-to-stock-Compressed", candidate, stock)
        assert candidate is not None, "candidate exceeded predeclared timing cap"


if __name__ == "__main__":
    main()
