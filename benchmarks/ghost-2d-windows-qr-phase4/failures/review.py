"""Find and replay an indexed Phase 4 failure group. No solves without --run."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "windows-qr-9031e3af"
LIMITS = {"physical": 1e-12, "equilibrated": 1e-12, "field": 1e-10}
MODES = ("full", "shortest", "active")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def inventory(root):
    path = root / "SHA256SUMS.txt"
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        h, name = line.split("  ", 1)
        p = (root / name).resolve()
        if not p.is_relative_to(root) or p in seen or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            raise ValueError(f"Invalid checksum or path for {name}")
        seen.add(p)
    return seen


def records():
    witnesses = table(DATA / "results" / "witnesses.csv")
    jobs = table(HERE / "jobs.csv")
    config = read(HERE / "settings.json")
    specs = {}
    realized = {
        r["run"]: r for sub in ("", "subsets") for r in table(DATA / "results" / sub / "runs.csv")
    }
    errors = {
        (r["run"], r["pol"]): r
        for sub in ("", "subsets")
        for r in table(DATA / "results" / sub / "accuracy.csv")
    }
    for path in sorted({r["manifest"] for r in jobs}):
        for v in read(DATA / path):
            assert v["label"] not in specs
            specs[v["label"]] = (path, v)
    index = {r["label"]: r for r in jobs}
    assert len(jobs) == len(index) == 787
    assert len(config) == 127 and set(config) == {r["settings"] for r in jobs}
    snapshots = {p.stem: read(p) for p in (HERE / "geometries").glob("*.json")}
    assert len(snapshots) == 27 and set(snapshots) == {r["geometry"] for r in jobs}
    for key, item in config.items():
        raw = json.dumps([item["options"], item["env"]], sort_keys=True).encode()
        assert hashlib.sha256(raw).hexdigest()[:16] == key
    for label, row in index.items():
        source, spec = specs[label]
        live = realized[label]
        settings = config[row["settings"]]
        opts, env = settings["options"], settings["env"]
        assert source == row["manifest"] and spec["case"] == row["geometry"] == live["case"]
        assert digest(snapshots[row["geometry"]]) == row["snapshot_sha256"] == live["snapshot"]
        assert row["complex_field_sha256"] == live["field"]
        assert row["adapter"] == live["adapter"] and row["backend"] == live["backend"]
        for k in ("profile", "variant", "threads", "degree", "width", "order"):
            assert str(spec[k]) == row[k] == live[k]
        assert spec["key"] == row["key"] and float(row["freq_GHz"]) == spec["freq"] == float(
            live["freq"]
        )
        assert live.get("settings", row["settings"]) == row["settings"]
        assert opts["basis_order"] == spec["degree"] and opts["angle_batch_size"] == spec["width"]
        assert opts["assembly_threads"] == opts["blas_threads"] == spec["threads"]
        assert opts["rhs_compression"] == spec["rhs"] and opts["mesh_strategy"] == "global"
        assert opts["factorization"] == ("dense" if spec["profile"] == "lu" else "compressed")
        assert opts["dense_residual_storage"] == ("disk" if spec.get("disk") else "auto")
        assert env["GHOST_2D_COATING_POTENTIAL"] == "standard"
        assert env["GHOST_HMATRIX_COATING_ACCURACY"] == (
            "tight" if spec["mode"] == "tight" else "standard"
        )
        assert env["GHOST_HMATRIX_EXPERIMENT"] == (
            "weighted" if spec["mode"] == "weighted" else "standard"
        )
        switch = {"qr": "1", "qroff": "1", "idle": "0", "idleoff": "0"}.get(spec["path"])
        assert env.get("GHOST_HMATRIX_SUPPORT_QR") == switch
        assert all(
            env[k] == str(spec["threads"])
            for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS")
        )
    covered = set()
    groups = {}
    for i, w in enumerate(witnesses, 1):
        group = f"F{i:03}"
        case = index[w["run"]]["geometry"]
        target, pol = w["metric"], w["pol"]
        result = {
            "id": group,
            "case": case,
            "classification": w["comparison"],
            "polarization": pol,
            "metric": target,
            "limit": LIMITS[target],
            "affected_in_full_sweep": int(w["affected"]),
            "affected_angles_degrees": w["angles"],
            "unknowns": int(w["n"]),
            "frequency_GHz": float(w["freq"]),
            "degree": int(w["degree"]),
            "threads": int(w["threads"]),
            "solver_channels": ["VV", "HH"],
            "units": "meters",
            "geometry_snapshot": snapshots[case],
            "snapshot_sha256": digest(snapshots[case]),
            "mesh_sha256": errors[w["run"], pol]["mesh"],
            "fit": specs[w["run"]][1]["mode"],
            "requests": {},
        }
        for mode in MODES:
            full = mode == "full"
            label = w["run" if full else mode]
            row = index[label]
            job = specs[label][1]
            record = errors[label, pol]
            lu = record["lu"]
            reference = specs[lu][1]
            assert row["geometry"] == case and record["mesh"] == result["mesh_sha256"]
            assert float(row["freq_GHz"]) == result["frequency_GHz"] and row["threads"] == w["threads"]
            assert row["degree"] == w["degree"] and row["variant"] == w["variant"]
            assert record["n"] == w["n"] and row["backend"] == "cpu_hmatrix"
            assert job["path"] == "qr" and job["rhs"] == "auto" and job["mode"] == result["fit"]
            assert lu == job["key"] + "-lu" and label in reference["sources"]
            assert (
                index[lu]["manifest"] == row["manifest"]
                and index[lu]["snapshot_sha256"] == row["snapshot_sha256"]
            )
            assert not any(
                specs[k][1].get("mapped") or specs[k][1].get("feed")
                for k in [lu, *reference["sources"]]
            )
            covered.update([lu, *reference["sources"]])
            if full:
                assert w["reference"] == lu and job["order"] == "grid"
                first, count = 0, 361
            else:
                assert job["order"].startswith("start") and record["parent"] == w["reference"]
                first, count = map(int, job["order"][5:].split("x"))
                assert count == int(w[mode + "_count"]) and count in (1, 32)
            assert int(record["columns"]) == count
            control = label[:-2] + "auto" if w["control"] else None
            if control:
                assert control in reference["sources"] and (not full or control == w["control"])
            angle = float(w["peak_angle"] if full else w[mode + "_peak_angle"])
            value = float(w["peak"] if full else w[mode + "_measured"])
            assert value > LIMITS[target] and first <= angle < first + count
            folder = "results/" if full else "results/subsets/"
            link = folder + "columns/" + lu + ".csv.gz"
            assert (DATA / link).is_file() and (DATA / folder / "dense" / (lu + ".csv.gz")).is_file()
            entry = {
                "run": label,
                "manifest": row["manifest"],
                "recorded_backend": row["backend"],
                "first_degree": first,
                "step_degrees": 1,
                "angles": count,
                "last_degree": first + count - 1,
                "configured_batch_width": job["width"],
                "observed_angle_degrees": angle,
                "observed_error": value,
                "gate_misses_in_channel": int(record[target + "_miss"]),
                "dense_reference": lu,
                "ordinary_control_for_regression": control,
                "all_captures_in_request": reference["sources"],
                "column_records": link,
                "field_sha256": row["complex_field_sha256"],
                "solver_settings": config[row["settings"]],
                "dense_settings_id": index[lu]["settings"],
            }
            if not full:
                entry["same_failing_angles"] = int(w[mode + "_same_angles"])
                entry["support_qr_attempts_in_channel"] = int(w[mode + "_attempts"])
                entry["full_channel_dense_peak"] = float(record["parent_peak"])
            if mode == "active":
                assert count == 32 and entry["support_qr_attempts_in_channel"] > 0
                entry["accepted_proposal"] = {
                    k: int(w["active_" + k])
                    for k in ("batch", "start", "width", "rows", "rank", "position")
                }
                entry["accepted_proposal"]["native_checked_error"] = float(w["active_checked"])
            result["requests"][mode] = entry
        groups[group] = result
    assert len(groups) == 136 and covered == set(index)
    return groups


def select(groups, ids, modes):
    labels = {}
    for name in ids:
        obj = groups[name]
        for mode in modes:
            rec = obj["requests"][mode]
            labels.setdefault(rec["dense_reference"], rec["run"])
    return list(labels.values())


def main():
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ids", nargs="*", help="Select IDs such as F005 F013 F032, or all")
    p.add_argument("--mode", choices=(*MODES, "all"), default="shortest")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument(
        "--check", action="store_true", help="Verify the inventories and all case files offline"
    )
    actions.add_argument(
        "--list", action="store_true", help="List the cases and their requested run labels"
    )
    actions.add_argument(
        "--run", action="store_true", help="Launch the Windows replay in an initialized study"
    )
    args = p.parse_args()
    if args.check or args.run:
        outer = inventory(ROOT)
        inner = inventory(DATA)
        assert (DATA / "SHA256SUMS.txt") in outer and len(inner) == 1574
        assert len(outer | inner) == len(outer) + len(inner)
        assert outer | inner == {
            p.resolve()
            for p in ROOT.rglob("*")
            if p.is_file() and p != ROOT / "SHA256SUMS.txt" and "__pycache__" not in p.parts
        }
    groups = records()
    if args.check:
        assert {p.stem for p in (HERE / "groups").glob("*.json")} == set(groups)
        for key, item in groups.items():
            assert read(HERE / "groups" / (key + ".json")) == item, key
        assert len(select(groups, groups, MODES)) == 200
        print(
            "Verified all 136 groups, 27 geometry snapshots, 200 requests, 787 jobs and both checksum inventories."
        )
        return
    if not args.ids and not args.list:
        p.error("Choose a case ID or use --list or --check.")
    ids = list(groups) if args.ids == ["all"] or not args.ids else list(dict.fromkeys(args.ids))
    if any(i not in groups for i in ids):
        p.error("Unknown group. Choose F001 through F136 or use all by itself.")
    modes = MODES if args.mode == "all" else (args.mode,)
    for name in ids:
        item = groups[name]
        assert read(HERE / "groups" / (name + ".json")) == item
        print(
            name,
            item["case"],
            item["polarization"],
            item["metric"],
            item["classification"],
            *(item["requests"][mode]["run"] for mode in modes),
        )
    labels = select(groups, ids, modes)
    print(
        f"{len(ids)} groups, {len(labels)} distinct requests. Each request includes its sibling captures and dense reference."
    )
    if args.list:
        return
    if not args.run:
        print("Preview only. After preparing a new Windows study, append --run to execute.")
        return
    required = ("QR_ROOT", "QR_RAW", "QR_BASE", "QR_PATCH", "FIT_EVIDENCE")
    if sys.platform != "win32" or not all(os.environ.get(k) for k in required):
        p.error("Use Windows after the documented new-study and enable-candidate steps.")
    study = Path(os.environ["QR_ROOT"]).resolve()
    raw = Path(os.environ["QR_RAW"]).resolve()
    if study == raw or study.is_relative_to(ROOT) or raw.is_relative_to(ROOT):
        p.error("The clean study and its raw outputs must be separate from this publication.")
    runner = study / "scripts" / "replay.py"
    for folder in ("scripts", "plans", "subsets"):
        for file in (DATA / folder).rglob("*"):
            if not file.is_file() or "__pycache__" in file.parts:
                continue
            match = study / file.relative_to(DATA)
            if not match.is_file() or file.read_bytes() != match.read_bytes():
                p.error("Study mismatch for " + file.relative_to(DATA).as_posix())
    sys.stdout.flush()
    subprocess.run([sys.executable, "-B", str(runner), *labels], check=True)


if __name__ == "__main__":
    main()
