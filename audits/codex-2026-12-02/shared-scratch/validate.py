"""Score fresh public-fixture solves on a dedicated, finite ext4 volume."""

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np
import psutil


MIB = 1024 ** 2
HERE = Path(__file__).resolve().parent


def compare_fields(actual_path, reference_path):
    errors = {}
    with np.load(actual_path, allow_pickle=False) as actual, np.load(reference_path, allow_pickle=False) as reference:
        for channel in ("TE", "TM"):
            a, b = actual[channel], reference[channel]
            assert a.shape == b.shape == (360,) and np.isfinite(a).all() and np.isfinite(b).all()
            a, b = a.reshape(2, 180), b.reshape(2, 180)
            errors[channel] = (np.max(np.abs(a - b), axis=1) / np.max(np.abs(b), axis=1)).tolist()
    assert max(max(values) for values in errors.values()) <= 1e-8, errors
    return errors


def disk_users(pid, directory):
    """Observe open named or unlinked temporary files on the measured volume."""
    users = set()
    try:
        parent = psutil.Process(pid)
        pids = [p.pid for p in parent.children(recursive=True)] + [pid]
    except psutil.NoSuchProcess:
        return users
    for member in pids:
        try:
            fds = Path(f"/proc/{member}/fd").iterdir()
            for fd in fds:
                try:
                    if os.readlink(fd).startswith(directory + "/"):
                        users.add(member)
                        break
                except OSError:
                    pass
        except OSError:
            pass
    return users


def run(args, label, product, workers, reference=None, require_parallel=False, allow_disk_error=False):
    out = args.results / label
    command = [
        sys.executable, str(HERE / "launch.py"), str(args.driver / "sweep.py"),
        "--root", str(product), "--geo", str(args.geo),
        "--freqs", "2.0,2.2", "--out", str(out),
        "--basis", "1", "--factorization", "dense", "--storage", "disk",
        "--workers", str(workers), "--no-interactive", "--tmp", str(args.scratch),
    ]
    child = subprocess.Popen(command)
    writers = set()
    simultaneous_disk_users = 0
    while child.poll() is None:
        current = disk_users(child.pid, str(args.scratch))
        writers.update(current)
        simultaneous_disk_users = max(simultaneous_disk_users, len(current))
        time.sleep(0.08)
    assert child.returncode == 0, (label, child.returncode)
    record = json.loads(out.with_suffix(".json").read_text())
    execution = record.get("frequency_execution") or {}
    summary = {
        "case": label, "cpu_budget": record["cpu_budget"], "requested_workers": workers,
        "mode": execution.get("mode"), "workers": execution.get("workers"),
        "maximum_active_workers": execution.get("maximum_active_workers"),
        "peak_procs": record["peak_processes"], "unique_observed_disk_users": len(writers),
        "max_simultaneous_disk_users": simultaneous_disk_users,
        "status": record["outcome"], "recovery_state": record.get("recovery_state"),
        "completed_ghz": [x[0] for x in record["completed"]], "walls": record["wall_seconds"],
        "summed_peak_tree_rss_mib": record["peak_tree_rss_mib"],
        "free_initial_mib": record["scratch_free_before_mib"], "free_min_mib": record["scratch_min_free_mib"],
        "free_final_mib": record["scratch_free_after_mib"], "remaining_files": record["scratch_files_after"],
        "active_worker_progress": [entry for entry in record["progress"] if "workers active" in entry[1]][-4:],
        "pool_counters": {k: v for k, v in execution.items() if "defer" in k or "lost" in k or "scratch" in k},
    }
    print("MEASURED", json.dumps(summary, sort_keys=True), flush=True)
    assert record["cpu_budget"] >= 2
    assert record["scratch_files_after"] == []
    assert abs(record["scratch_free_after_mib"] - record["scratch_free_before_mib"]) < 2
    if record["outcome"] != "returned":
        text = str(record.get("exception_text", ""))
        print("REFUSAL", label, record.get("exception_type"), text[:200], flush=True)
        assert allow_disk_error and record["outcome"] == "raised" and (
            "No space left" in text or "nsufficient temporary disk space" in text
        ), (label, text)
        assert record["recovery_state"] == "failed" and len(record["completed"]) < 2
        return
    assert sorted(summary["completed_ghz"]) == [2.0, 2.2] and record["recovery_state"] == "completed"
    assert len(record["recovery_completed_files"]) == 2 and record["quality_gate"]["passed"]
    assert record["scratch_free_before_mib"] - record["scratch_min_free_mib"] > 0.8 * 16*args.panels**2/MIB
    if require_parallel:
        assert execution.get("mode") == "parallel" and execution.get("maximum_active_workers") == 2
        assert simultaneous_disk_users >= 2, "funded run never demonstrated simultaneous disk users"
    if reference is not None:
        print("FIELD_ERRORS", label, json.dumps(compare_fields(out.with_suffix(".npz"), reference)), flush=True)


def main():
    ap = argparse.ArgumentParser()
    for name in ("driver", "stock", "candidate", "scratch", "results"):
        ap.add_argument("--"+name, type=Path, required=True)
    ap.add_argument("--case", choices=("baseline", "candidate", "large"), required=True)
    args = ap.parse_args()
    for name in ("driver", "stock", "candidate", "scratch", "results"):
        setattr(args, name, getattr(args, name).resolve())
    args.results.mkdir(parents=True, exist_ok=True)
    args.panels = 10000 if args.case == "large" else 3500
    args.geo = args.results / "public_reference.geo"
    subprocess.run([sys.executable, str(args.driver/"geos.py"), "dense", str(args.panels), str(args.geo)], check=True)
    volume = args.scratch.parent
    assert os.path.ismount(volume) and volume != Path("/") and subprocess.check_output(
        ["findmnt", "-n", "-o", "FSTYPE", "--target", str(volume)], text=True
    ).strip() == "ext4"
    assert shutil.disk_usage(volume).total < 2500*MIB
    filler = volume/"headroom-control"
    def set_free(mib):
        filler.unlink(missing_ok=True)
        free = shutil.disk_usage(volume).free
        amount = free - mib*MIB
        if amount > 0:
            with filler.open("wb") as output:
                os.posix_fallocate(output.fileno(), 0, amount // 4096 * 4096)
        actual = shutil.disk_usage(volume).free / MIB
        assert abs(actual-mib) <= 2, (actual, mib)
        print("VOLUME", args.case, "available MiB", actual, flush=True)
    if args.case == "large":
        set_free(2177)
        run(args, "candidate_10000_tight_auto_workers", args.candidate, "auto",
            args.driver/"results/q1/S_disk.npz")
        return
    set_free(300)
    run(args, "baseline_serial", args.stock, 1)
    serial = args.results/"baseline_serial.npz"
    if args.case == "baseline":
        run(args, "baseline_tight_two", args.stock, 2, serial, allow_disk_error=True)
        set_free(600)
        run(args, "baseline_funded_two", args.stock, 2, serial, require_parallel=True)
        return
    run(args, "candidate_tight_two", args.candidate, 2, serial)
    run(args, "candidate_tight_auto_workers", args.candidate, "auto", serial)
    set_free(600)
    run(args, "candidate_funded_two", args.candidate, 2, serial, require_parallel=True)
    run(args, "candidate_funded_auto_workers", args.candidate, "auto", serial)


if __name__ == "__main__":
    main()
