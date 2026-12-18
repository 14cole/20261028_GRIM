"""Search the 54-subdivision E crossing at 237 degrees with the existing QR.

This linearized diagnostic fixes the direct residual and denominator for
one column. It does not replace a solve. Confirm every chosen window on
the unmodified public and experimental paths, each against a new dense LU.
"""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from tables import write

ROOT = RAW / "e-window"
KEYS = ("limit54t1", "limit54t4")
ANGLE = 237


def one(k):
    import numpy as np

    import observer
    import worker
    from coarse_windows import fixture
    from metrics import fetch, independent

    fixture()
    orig = RAW / (k + "-lu")
    old = read(orig / "worker.json")
    job = dict(old["job"], sources=[])
    setup(check(setup_job(job)))
    from ghost_backend.linalg import sweep

    dest = ROOT / k
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=job))
    dense = observer.dense
    predictions = []
    slots = []
    path = RAW / (k + "-t-off")
    batches = read(path / "worker.json")["batches"]
    loads = [fetch(path, b, "b") for b in batches if b["pol"] == "HH"]
    B = np.column_stack(loads)
    assert B.shape[1] == 361

    def inspect(folder, spec, f, b, y, event):
        dense(folder, spec, f, b, y, event)
        if event["pol"] != "HH":
            return
        start = event["start"]
        assert np.array_equal(b, B[:, start : start + b.shape[1]])
        if start != 0:
            return
        x = fetch(path, batches[2], "x")
        assert batches[2]["mesh"] == event["mesh"]
        R = b - f.a @ x
        v = independent(f, x, b, R)
        row = f._condition_scaling[0]
        denominator = v[3, ANGLE]
        r = R[:, ANGLE]
        direct = v[2, ANGLE] / denominator
        assert direct > 1e-12
        best = None
        for start in range(ANGLE - 31, ANGLE + 1):
            for width in range(32, 21, -1):
                if start + width <= ANGLE or sweep._auto_qr_cannot_pay(len(B), width):
                    continue
                f.checkpoint()
                rhs = B[:, start : start + width].copy()
                scale = abs(rhs).max(1)
                scale[scale == 0] = 1
                target = rhs / scale[:, None]
                norm = sweep._frobenius_norm(target)
                maxrank = int(np.ceil(sweep.AUTO_MAX_RANK_FRACTION * width)) - 1
                q, t = sweep._sweep_qr(target, 2e-15 * norm, maxrank, {}, f.checkpoint)
                entry = dict(
                    key=k, angle=ANGLE, start=start, width=width, direct=direct, denominator=denominator
                )
                predictions.append(entry)
                if q is None:
                    entry["state"] = "rank"
                    continue
                err = q @ t - target
                rate = sweep._frobenius_norm(err) / norm
                entry.update(rank=q.shape[1], representation=rate)
                if rate > 1e-14:
                    entry["state"] = "representation"
                    continue
                dq = scale * err[:, ANGLE - start]
                value = (abs(r - dq) / row).sum() / denominator
                entry.update(state="screened", estimate=value)
                if best is None or value < best[0]:
                    best = (value, dq.copy())
        assert best
        for i, z in enumerate(best[1]):
            slots.append(
                dict(
                    key=k,
                    row=i,
                    scale=row[i],
                    direct_re=r[i].real,
                    direct_im=r[i].imag,
                    defect_re=z.real,
                    defect_im=z.imag,
                )
            )

    with patch.object(observer, "dense", inspect):
        worker.main(dest)
    new = read(dest / "worker.json")
    assert new["field_sha"] == old["field_sha"]
    for before, after in zip(old["batches"], new["batches"], strict=True):
        assert all(
            before[j] == after[j] for j in ("solution", "mesh", "rhs", "lu_physical", "lu_equilibrated")
        )
    dump(dest / "screen.json", dict(predictions=predictions, slots=slots))


def run():
    from design import task
    from reduce_case import plan

    trials = []
    data = []
    rows = []
    for k in KEYS:
        fn = ROOT / k / "screen.json"
        job = read(RAW / (k + "-lu") / "worker.json")["job"]
        if not fn.exists():
            temp = ROOT / "tmp"
            temp.mkdir(exist_ok=True, parents=True)
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", k],
                check=True,
                env=env,
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
            )
        screen = read(fn)
        data.extend(screen["predictions"])
        rows.extend(screen["slots"])
        top = min(
            (v for v in screen["predictions"] if v["state"] == "screened"), key=lambda v: v["estimate"]
        )
        start, width = top["start"], top["width"]
        print(k, "best", start, width, top["estimate"], flush=True)
        key = f"escan{k}a{start}w{width}"
        case = task(
            key, job["case"], threads=job["threads"], degree=3, width=width, order=f"start{start}x32"
        )
        trials.append((case, ["t-auto", "t-qr"], k))
    write("tests/e_screen", data)
    write("tests/e_terms", rows, zipped=True)
    print(len(plan("smallerE", trials)), "confirmation jobs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--one", choices=KEYS)
    args = parser.parse_args()
    if args.one:
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
