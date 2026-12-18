"""Verify the supplied data locally. No code or binaries from the kit are executed."""

import argparse
import hashlib
import statistics
import subprocess
import zipfile
from pathlib import Path

import numpy as np

from config import FIELD, LIMIT, POL, RAW, ROOT, read, sha
from tables import write

REVIEW = RAW / "review"
KIT = REVIEW / "kit"
META = read(ROOT / "patch.json")
ARCHIVE = "GHOST-2D-Windows-fit-review.zip"


def retrieve(repository):
    REVIEW.mkdir(exist_ok=True, parents=True)
    for name, expected in ((ARCHIVE, META["kit_sha256"]), (META["file"], META["patch_sha256"])):
        file = REVIEW / name
        if not file.exists():
            value = subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(repository),
                    "cat-file",
                    "blob",
                    META["source"] + ":" + META["source_branch"] + "/" + name,
                ]
            )
            assert hashlib.sha256(value).hexdigest() == expected
            file.write_bytes(value)
        assert sha(file) == expected
    with zipfile.ZipFile(REVIEW / ARCHIVE) as f:
        assert f.testzip() is None and f.read(META["file"]) == (ROOT / META["file"]).read_bytes()
        for p in f.infolist():
            dest = (KIT / p.filename).resolve()
            assert dest.is_relative_to(KIT) and ":" not in p.filename
            if p.is_dir():
                continue
            dest.parent.mkdir(exist_ok=True, parents=True)
            if dest.exists():
                assert dest.read_bytes() == f.read(p)
            else:
                dest.write_bytes(f.read(p))


def summary(geom, mode, n, peak, p, e, requests, rank):
    x = np.asarray(peak)
    p, e = [np.asarray(a) for a in (p, e)]
    assert x.shape == p.shape == e.shape == (361, 2)
    assert all(np.isfinite(z).all() and np.min(z) >= 0 for z in [x, p, e])
    fail = (p > LIMIT) | (e > LIMIT) | (x > FIELD)
    return [
        dict(
            case=geom,
            variant=mode,
            pol=pol,
            n=n,
            columns=361,
            requests=requests,
            max_rank=rank,
            physical=max(p[:, i]),
            equilibrated=max(e[:, i]),
            field=max(x[:, i]),
            e_angle=np.argmax(e[:, i]),
            field_angle=np.argmax(x[:, i]),
            p_miss=int(sum(p[:, i] > LIMIT)),
            e_miss=int(sum(e[:, i] > LIMIT)),
            f_miss=int(sum(x[:, i] > FIELD)),
            any_miss=int(sum(fail[:, i])),
        )
        for i, pol in enumerate(POL)
    ]


def arrays(batch):
    return [np.concatenate([b[v] for b in batch]).reshape(2, 361).T for v in ("physical", "equil")]


def run():
    out = KIT / "out"
    fixtures = read(KIT / "fixtures.json")
    local = read(ROOT / "snapshots.json")
    info = []
    comparison = []
    for geom, desc in fixtures.items():
        assert all(local[geom][k] == desc[k] for k in ("snapshot_sha256", "settings", "source"))
        if geom == "coatLarge":
            continue
        a = read(out / ("transfer-" + geom + ".json"))
        assert a["snapshot"] == desc["snapshot_sha256"]
        modes = {
            "std": "s-off",
            "weighted-off": "w-off",
            "tight-off": "t-off",
            "weighted-auto": "w-auto",
            "weighted-qr": "w-qr",
        }
        for key, r in a["runs"].items():
            info.extend(
                summary(
                    geom,
                    modes[key],
                    r["dofs"],
                    r["field"],
                    *arrays(r["columns"]),
                    r["requests"],
                    r["rank"],
                )
            )
    names = {
        "main-stock": "s-auto",
        "main-qr": "t-qr",
        "main-auto": "t-auto",
        "main-weight-auto": "w-auto",
        "main-weight-qr": "w-qr",
    }
    for ref in ["stock-audit", "current-audit", "main-audit", "weight-audit"]:
        z = read(out / (ref + ".json"))
        lu = np.load(out / (ref + ".npy"), allow_pickle=False)
        assert z["snapshot"] == fixtures["coatLarge"]["snapshot_sha256"] and z["mode"] == "dense"
        for label, batch in z["audit"].items():
            a = read(out / (label + ".json"))
            assert a["snapshot"] == z["snapshot"] and a["threads"] == 1
            assert [b["count"] for b in a["batches"]] == [256, 105] * 2
            u = np.load(out / (label + ".npy"), allow_pickle=False)
            e = abs(u - lu) / abs(lu).max(axis=0)
            h = a["sampling"]
            assert h[0]["geometry_coefficients"] == h[1]["geometry_coefficients"]
            mode = names[label]
            info.extend(
                summary(
                    "coatLarge",
                    mode,
                    a["dofs"],
                    e,
                    *arrays(batch),
                    h[0]["geometry_coefficients"],
                    max(b["max_rank"] for b in h),
                )
            )
            wk = "switch1" if mode.endswith("qr") else "main1"
            win = np.load(RAW / (wk + "-" + mode) / "fields.npy", allow_pickle=False)
            wlu = np.load(RAW / (wk + "-lu") / "fields.npy", allow_pickle=False)
            for i, pol in enumerate(POL):
                comparison.append(
                    dict(
                        variant=mode,
                        pol=pol,
                        label=label,
                        linux_reference=ref,
                        linux_workers=a["threads"],
                        linux_lu_workers=z["threads"],
                        windows_workers=1,
                        windows_lu_workers=1,
                        dense_peak_difference=max(abs(lu[:, i] - wlu[:, i])) / max(abs(wlu[:, i])),
                        solution_field_difference=max(abs(u[:, i] - win[:, i])) / max(abs(wlu[:, i])),
                        linux_peak=max(e[:, i]),
                        windows_peak=max(abs(win[:, i] - wlu[:, i])) / max(abs(wlu[:, i])),
                    )
                )
    candidates = [r for r in info if r["variant"] == "w-qr"]
    assert len(candidates) == 12
    print(
        "Linux kit QR weighted",
        sum(r["columns"] for r in candidates),
        sum(r["any_miss"] for r in candidates),
        max(r["field"] for r in candidates),
    )
    print(
        "Linux primary counts",
        {
            mode: sum(r["e_miss"] for r in info if r["case"] == "coatLarge" and r["variant"] == mode)
            for mode in names.values()
        },
    )
    write("kit/accuracy", info)
    write("kit/platforms", comparison)
    write("kit/fixtures", [dict(case=k, **v) for k, v in fixtures.items()])
    runs = [read(out / f"time-{n}.json") for n in range(1, 9)]
    changes = []
    for group, u in (("cost", runs[:4]), ("default", runs[4:])):
        assert [r["mode"] for r in u] == [u[0]["mode"], "weighted", "weighted", u[0]["mode"]]
        assert all(r["exact_match"] for r in u)
        left = statistics.mean([u[0]["seconds"], u[3]["seconds"]])
        right = statistics.mean([u[1]["seconds"], u[2]["seconds"]])
        changes.append(
            dict(
                contrast=group,
                pairs=2,
                control=left,
                candidate=right,
                pct_of_means=100 * (right / left - 1),
                pair1=100 * (u[1]["seconds"] / u[0]["seconds"] - 1),
                pair2=100 * (u[2]["seconds"] / u[3]["seconds"] - 1),
            )
        )
    print("Linux supplied timing changes", changes)
    write("kit/timing", changes)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path)
    p.add_argument("--extract-only", action="store_true")
    args = p.parse_args()
    retrieve(args.repo)
    if not args.extract_only:
        run()
