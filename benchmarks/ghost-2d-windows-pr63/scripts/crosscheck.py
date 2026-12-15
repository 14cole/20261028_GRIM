"""Independent checks using only the Python standard library and the saved raw files."""

import ast
import csv
import datetime
import hashlib
import itertools
import json
import math
import os
import re
import struct
import zipfile
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O.")
root = Path(os.environ["BENCH_OUTPUT"]).resolve()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_npy_v1(z, name):
    blob = z.read(name + ".npy")
    assert blob[:8] == b"\x93NUMPY\x01\x00"
    stop = 10 + int.from_bytes(blob[8:10], "little")
    header = ast.literal_eval(blob[10:stop].decode("latin1"))
    return header, blob[stop:]


def windows():
    analysis = read(root / "analysis.json")
    peaks = []
    durations = []
    asm = []
    fields = []
    telemetry = []
    retries = []
    work = []
    for name in ("A1", "B1", "B2", "A2"):
        p = root / name
        proc = read(p / "process.json")
        raw = read(p / "intervals.json")
        cpu = read(p / "atexit.json")
        rows = list(csv.reader((p / "samples.csv").open()))
        times = [list(map(float, r)) for r in rows[1:]]
        assert len(times) == proc["samples"]
        assert all(y[0] > x[0] and y[2] >= x[2] and y[4] >= x[4] for x, y in zip(times, times[1:]))
        assert cpu["mem"]["peak_wset"] == proc["post_peak_bytes"] == raw[-1]["cumulative_peak"]
        assert proc["post_peak_bytes"] >= max(t[2] for t in times)
        assert max(t[1] for t in times) <= proc["post_peak_bytes"]
        wall = (
            datetime.datetime.fromisoformat(proc["end"])
            - datetime.datetime.fromisoformat(proc["start"])
        ).total_seconds()
        assert abs(wall - proc["seconds"]) < 0.15
        peaks.append(proc["post_peak_bytes"] / 1048576)
        durations.append(proc["seconds"])
        logs = (p / "stdout.txt").read_text(encoding="utf-8")
        batches = re.findall(
            r"(VV|HH): Experimental CPU: solved (\d+) of 361 angles at ([0-9.]+) GHz", logs
        )
        assert [(pol, int(count), float(f)) for pol, count, f in batches] == [
            (pol, c, f) for f in range(1, 11) for pol in ("VV", "HH") for c in (256, 361)
        ]
        assert not re.search(r"(retry|fallback|quality warning|checkpoint|resum)", logs, re.I)
        assert not (p / "stderr.txt").stat().st_size
        digest = hashlib.sha256()
        assembly = 0.0
        archives = sorted((p / "fields").glob("*/*.grim"))
        assert len(archives) == len(raw) == 10
        for f, (archive, period) in enumerate(zip(archives, raw), 1):
            assert period["ghz"] == f
            with zipfile.ZipFile(archive) as z:
                assert z.testzip() is None
                header, data = read_npy_v1(z, "rcs_complex")
                assert (
                    header["descr"] == "<c16"
                    and header["shape"] == (361, 1, 1, 2)
                    and not header["fortran_order"]
                )
                assert len(data) == 722 * 16 and all(
                    math.isfinite(x) for x in struct.unpack("<1444d", data)
                )
                digest.update(data)
                head, data = read_npy_v1(z, "solver_metadata_json")
                meta = json.loads(data.decode("utf-32-le").rstrip("\0"))["metadata"]
            assert meta["quality_gate"]["passed"] and not any(meta["mirror_factors"].values())
            assert meta["warnings"] == [
                "Geometry contains 4 high-degree node(s) (>2 connected primitives)."
            ]
            assert not meta.get("angle_batch_recovery")
            for pol in ("VV", "HH"):
                gate = meta["quality_gate"]["channels"][pol]
                assert gate["passed"] and gate["values"]["residual_nonfinite_count"] == 0
                assert (
                    not gate["values"]["condition_est_computed"]
                    and gate["thresholds"]["residual_norm_max"] == 1e-6
                )
                (rhs,) = meta["sweep_compression"][pol]
                assert rhs["input_columns"] == 361
                (factor,) = meta["channel_metadata"][pol]["compressed_factors"]
                op = factor["compressed"]
                assert (
                    op["operator"] == "hmatrix"
                    and not op.get("hmatrix_fallback")
                    and factor["factorizations"] == 1
                )
                assert factor["max_sampled_backward_error"] <= 1e-12
                if rhs["fallback_batches"]:
                    assert rhs["fallback_columns"] == 256 and rhs["auto_suspended"] == "fallback"
                    assert (
                        rhs["max_reconstructed_backward_error"] > 1e-12
                        and rhs["suspended_batches"] == 1
                    )
                    retries.append(
                        dict(
                            run=name,
                            GHz=f,
                            polarization=pol,
                            rejected_columns=rhs["fallback_columns"],
                            rejected_max_error=rhs["max_reconstructed_backward_error"],
                            final_max_sampled=factor["max_sampled_backward_error"],
                            final_max_backward=factor["max_backward_error"],
                            residual=gate["values"]["residual_norm_max"],
                        )
                    )
                work.append(
                    dict(
                        run=name,
                        GHz=f,
                        pol=pol,
                        **{
                            key: op[key]
                            for key in (
                                "unknowns",
                                "geometry_queries",
                                "geometry_coefficients",
                                "retained_bytes",
                                "sampled_rows",
                                "max_rank",
                                "interaction_lists",
                                "dense_interaction_lists",
                                "validation_seed",
                            )
                        },
                        solved_columns=rhs["solved_columns"],
                        refinements=factor["refinement_steps"],
                        inverse_bytes=factor["preconditioners"][-1]["bytes"],
                        inverse_rank=factor["preconditioners"][-1]["max_rank"],
                        sample_row_bytes=op["sample_row_storage_bytes"],
                        sampled_backward=factor["max_sampled_backward_error"],
                        accepted_backward=factor["max_backward_error"],
                        residual=gate["values"]["residual_norm_max"],
                    )
                )
            profile = meta["runtime_profile"]
            stage = profile["stage_seconds"]["compressed_assembly"]
            assembly += stage
            window = [t for t in times if period["start"] <= t[0] <= period["end"]]
            longest = max(
                (
                    group[-1][0] - group[0][0],
                    group[0][0],
                    group[-1][0],
                    len(group),
                    group[-1][5] - group[0][5],
                )
                for _, g in itertools.groupby(window, key=lambda t: t[4])
                for group in [list(g)]
            )
            sampled = max(t[1] for t in window) / 1048576
            assert sampled == proc["frequencies"][f - 1]["sampled_MiB"]
            telemetry.append(
                dict(
                    run=name,
                    GHz=f,
                    wall_s=period["end"] - period["start"],
                    assembly_s=stage,
                    sampled_cpu_s=window[-1][4] - window[0][4],
                    sampled_peak_MiB=sampled,
                    cumulative_peak_MiB=period["cumulative_peak"] / 1048576,
                    no_cpu_s=longest[0],
                    offset_s=longest[1] - period["start"],
                    unchanged_samples=longest[3],
                    system_busy_s_during=longest[4],
                    sample_gap_max_s=max(b[0] - a[0] for a, b in zip(window, window[1:])),
                    sample_count=len(window),
                )
            )
        asm.append(assembly)
        fields.append(digest.hexdigest())
        assert fields[-1] == read(p / "summary.json")["sha256"]
    assert len(set(fields)) == 1
    assert [(r["run"], r["GHz"], r["polarization"]) for r in retries] == [
        (n, f, "HH") for n in ("A1", "B1", "B2", "A2") for f in (8, 9, 10)
    ]
    for f in range(1, 11):
        for pol in ("VV", "HH"):
            block = [r for r in work if r["GHz"] == f and r["pol"] == pol]
            assert len(block) == 4
            assert all(
                len(set(r[k] for r in block)) == 1
                for k in block[0]
                if k
                not in (
                    "run",
                    "validation_seed",
                    "sampled_backward",
                    "accepted_backward",
                    "residual",
                )
            )
            assert len({r["validation_seed"] for r in block}) == 4
    for metric, vals in [("seconds", durations), ("peak_MiB", peaks), ("assembly_s", asm)]:
        a, b, c, d = vals
        ref = analysis["metrics"][metric]
        assert math.isclose(100 * ((b + c) / (a + d) - 1), ref["percent"], abs_tol=1e-10)
        assert math.isclose(b - a, ref["change1"]) and math.isclose(c - d, ref["change2"])
    for filename, items in [
        ("telemetry.csv", telemetry),
        ("retries.csv", retries),
        ("work.csv", work),
    ]:
        with (root / filename).open("w", newline="") as out:
            w = csv.DictWriter(out, fieldnames=items[0].keys())
            w.writeheader()
            w.writerows(items)
    print(
        "Verified raw bytes, ZIP CRCs, batches, working-set peaks, work counts, quality gates, retries and pairs.",
        fields[0],
    )
    print("Longest run of unchanged CPU time:", max(telemetry, key=lambda r: r["no_cpu_s"]))


if __name__ == "__main__":
    windows()
