"""Link same-process airfoil sweeps to their stand-alone solution and dense records."""

import argparse
import hashlib

import numpy as np

from additional_sweeps import terminal_reference
from config import FIELD, LIB, MAIN, RAW, ROOT, patched, read
from paired import compare
from resources import MIB, activity, detail, get, topology
from sequence import create
from tables import OUT, write

COUNTS = "solved_columns fallback_batches fallback_columns accepted_batches support_qr_attempts support_rows_skipped refinement_steps sheet_corrected_columns".split()


def load(label):
    a = np.load(RAW / label / "fields.npy", allow_pickle=False)
    w = read(RAW / label / "worker.json")
    assert (
        a.shape == (361, 2)
        and np.isfinite(a).all()
        and w["field_sha"] == hashlib.sha256(a.tobytes()).hexdigest()
    )
    return a, w


def collect(plan="whole", partial=False):
    signatures = create()
    jobs = read(ROOT / "sequences" / (plan + ".json"))
    rows = []
    steps = []
    factors = []
    carriers = []
    mismatches = []
    changed = []
    flags = []
    for j in jobs:
        label = j["label"]
        folder = RAW / label
        if partial and not (folder / "done.json").exists():
            continue
        d = read(folder / "done.json")
        assert d["exit"] == 0 and d["job"] == j and d["revision"] == MAIN
        assert d["inputs"] == {
            k: v for k, v in signatures.items() if k != "patch.json" or patched(j["path"])
        }
        phase = dict(
            run=label,
            **get(
                j,
                "profile phase group key contrast case freq degree threads order width variant pair repeat sequence side capture",
            ),
            **get(
                d,
                "start end wall_s cpu_s user_s system_s peak_MiB peak_commit_MiB peak_private_sample_MiB free_low_MiB other_pct samples overlay field same_field scratch_peak scratch_final faults",
            ),
            **activity(folder, d),
        )
        phase.update(
            backend=d["backend"],
            dofs=0,
            panels=0,
            input="airfoil",
            snapshot="",
            observer_s=0,
            solver_cpu_s=0,
            solver_s=0,
            cpu_cores=d["cpu_s"] / d["wall_s"],
        )
        times = read(folder / "intervals.json")
        assert len(times) == len(j["steps"])
        arrays = []
        for step, time in zip(j["steps"], times, strict=True):
            f = step["label"]
            freq = int(step["freq"])
            assert freq == time["freq"]
            a, w = load(f)
            arrays.append(a)
            assert w["job"] == step and w["pid"] == d["pid"]
            native = read(RAW / f / "native.json")
            assert native["sha256"] == LIB and native["cutoff"] == 1024
            meta = read(RAW / f / "meta.json")
            assert meta["quality_gate"]["passed"] and meta["condition_est_computed"]
            old = step["key"] + "-" + j["variant"]
            prior, original = load(old)
            assert read(RAW / f / "input.json") == read(RAW / old / "input.json")
            assert read(RAW / f / "options.json") == read(RAW / old / "options.json")
            ref = terminal_reference() if step["key"] == "air10t1" else step["key"] + "-lu"
            dense, _ = load(ref)
            diff = abs(a - dense) / abs(dense).max(0)
            linked = label + "-" + str(freq)
            row = dict(
                run=label,
                step=linked,
                label=f,
                profile=j["profile"],
                variant=j["variant"],
                frequency=freq,
                source=old,
                backend=w["backend"],
                n=w["dofs"],
                elapsed_s=time["step_s"],
                solver_s=w["solver_s"],
                solver_cpu_s=w["solver_cpu_s"],
                peak_so_far_MiB=time["peak"] / MIB,
                field=w["field_sha"],
                same_field=w["field_sha"] == original["field_sha"],
                max_field_change=np.max(abs(a - prior) / abs(dense).max(0)),
                VV=diff[:, 0].max(),
                HH=diff[:, 1].max(),
                field_misses=int(np.sum(diff > FIELD)),
                VV_missed=int(np.sum(diff[:, 0] > FIELD)),
                HH_missed=int(np.sum(diff[:, 1] > FIELD)),
            )
            if not row["same_field"]:
                series_delta = abs(a - prior) / abs(dense).max(0)
                for ip, pol in enumerate(("VV", "HH")):
                    for ix, angle in enumerate(read(RAW / f / "input.json")["angles"]):
                        changed.append(
                            dict(
                                run=f,
                                capture=old,
                                pol=pol,
                                position=ix,
                                angle=angle,
                                real=a[ix, ip].real,
                                imag=a[ix, ip].imag,
                                field=diff[ix, ip],
                                delta_from_capture=series_delta[ix, ip],
                            )
                        )
            if step["profile"] == "capture":
                row["same_x"] = True
                for x, y in zip(original["batches"], w["batches"], strict=True):
                    assert all(x[k] == y[k] for k in ("mesh", "rhs", "pol", "start", "count"))
                    carriers.append(
                        dict(
                            run=label,
                            label=f,
                            source=old,
                            freq=freq,
                            **get(
                                y,
                                "index pol count mesh rhs solution retained_r before after active_rows fallback_batches fallback_columns retry_s native_checks failed_count",
                            ),
                            same_x=x["solution"] == y["solution"],
                            same_r=x["retained_r"] == y["retained_r"],
                        )
                    )
                    if x["solution"] != y["solution"] or x["retained_r"] != y["retained_r"]:
                        row["same_x"] = False
                if not row["same_x"]:
                    mismatches.append(f)
            else:
                assert not w["batches"] and w["observer_s"] == 0
            pair = detail(dict(step, run=linked), meta)
            for item in pair:
                native_sw = meta["channel_metadata"][item["pol"]]["sweep_compression"][0]
                item.update(
                    {k: native_sw.get(k, 0) for k in ("support_qr_attempts", "support_rows_skipped")}
                )
            factors.extend(pair)
            row.update(topology(pair))
            for k in COUNTS:
                row[k] = sum(z[k] or 0 for z in pair)
            row["same_routing"] = all(
                row[k] == sum(b[k] for b in original["batches"])
                for k in ("solved_columns", "accepted_batches", "fallback_batches", "fallback_columns")
            )
            stages = meta["runtime_profile"]["stage_seconds"]
            for key, stage in dict(
                assembly_s="compressed_assembly",
                hmatrix_s="hmatrix_assembly",
                operators_s="operators",
                factor_s="factorization",
                angular_s="rhs_compression",
                linear_s="linear_solve",
                condition_s="condition_estimation",
                excitation_s="excitation",
                projection_s="far_field",
            ).items():
                if stage in stages:
                    row[key] = stages[stage]
            for k in (
                COUNTS
                + "solver_s solver_cpu_s assembly_s hmatrix_s operators_s factor_s angular_s linear_s condition_s excitation_s projection_s coefficients queries".split()
            ):
                if k in row:
                    phase[k] = phase.get(k, 0) + row[k]
            for k in ("op_MiB", "inv_MiB", "storage_MiB", "max_rank", "inv_rank"):
                if k in row:
                    phase[k] = max(phase.get(k, 0), row[k])
            phase["dofs"] = max(w["dofs"], phase["dofs"])
            phase["panels"] = max(meta["panel_count"], phase["panels"])
            phase["observer_s"] += w["observer_s"]
            if phase["snapshot"]:
                assert phase["snapshot"] == w["snapshot"]
            phase["snapshot"] = w["snapshot"]
            steps.append(row)
        assert hashlib.sha256(np.stack(arrays).tobytes()).hexdigest() == d["field"]
        phase["matched_steps"] = sum(r["same_field"] for r in steps if r["run"] == label)
        phase["same_routing"] = all(r["same_routing"] for r in steps if r["run"] == label)
        if (
            not phase["same_routing"]
            or phase["other_pct"] >= 25
            or phase["flat_s"] >= 0.5
            or phase["max_sample_gap_s"] >= 0.5
            or phase["matched_steps"] < len(arrays)
        ):
            flags.append(phase)
        rows.append(phase)
    dest = (RAW / "series-preview" if partial else OUT) / "series" / plan
    for title, t in (
        ("runs", rows),
        ("steps", steps),
        ("factors", factors),
        ("linked", carriers),
        ("flags", flags),
    ):
        write(title, t, dest)
    if changed:
        write("timed_differences", changed, dest, zipped=True)
    if plan in ("whole", "one", "follow", "recheck") and not partial:
        p, s = compare([r for r in rows if r["profile"] == "plain"])
        write("pairs", p, dest)
        write("contrasts", s, dest)
    print(
        len(rows), "series", len(steps), "steps", len(carriers), "linked batches", len(flags), "flags"
    )
    print("solution differences to investigate", mismatches)
    if mismatches:
        raise SystemExit(2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true")
    sel = ap.add_mutually_exclusive_group()
    for key in ("pilot", "one", "follow", "recheck"):
        sel.add_argument("--" + key, dest="plan", action="store_const", const=key)
    args = ap.parse_args()
    collect(args.plan or "whole", args.partial)
