"""Find short angle windows for observed P2/P3 regressions.

Diagnostic screen only. Use the dense dual response to the ordinary initial QR
representation discrepancy. No field or gate in this approximation substitutes
for the subsequent actual solver and independent identical-mesh LU.
"""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from tables import write

ROOT = RAW / "angle-probe"
CASES = {
    "coatHighP2": ("s", [194, 195]),
    "coatHighP3": ("t", [214, 345, 346]),
    "coatHighP3t1": ("t", [214, 345, 346]),
}


def screen(key, mode, angles, b, z, checkpt):
    import numpy as np
    from ghost_backend.linalg import sweep

    from extract import fields

    ref = fields(key + "-lu")[:, 1]
    peak = max(abs(ref))
    # Same fit on the same mesh. Only ranking candidate windows here.
    fixed = fields(key + "-" + mode + "-qr")[:, 1] - ref
    actual = fields(key + "-" + mode + "-auto")[:, 1] - ref
    results = []
    for start in range(330):
        selected = [(i, a) for i, a in enumerate(angles) if start <= a < start + 32]
        if not selected:
            continue
        local = max(abs(ref[start : start + 32]))
        for count in range(32, 21, -1):
            if not any(a < start + count for _, a in selected):
                continue
            if sweep._auto_qr_cannot_pay(len(b), count):
                continue
            rhs = b[:, start : start + count].copy()
            scale = abs(rhs).max(1)
            mask = scale == 0
            scale[mask] = 1.0
            target = rhs / scale[:, None]
            norm = sweep._frobenius_norm(target)
            rmax = int(np.ceil(sweep.AUTO_MAX_RANK_FRACTION * count)) - 1
            q, r = sweep._sweep_qr(target, 2e-15 * norm, rmax, {}, checkpt)
            for i, a in selected:
                if a >= start + count:
                    continue
                item = dict(
                    key=key,
                    pol="HH",
                    angle=a,
                    start=start,
                    count=32,
                    width=count,
                    full_auto=abs(actual[a]) / peak,
                    full_support=abs(fixed[a]) / peak,
                    peak=peak,
                    local=local,
                )
                results.append(item)
                if q is None:
                    item["state"] = "rank"
                    continue
                err = q @ r - target
                rate = sweep._frobenius_norm(err) / norm
                item.update(representation=rate, rank=q.shape[1])
                if rate > 1e-14:
                    item["state"] = "representation"
                    continue
                delta = scale * err[:, a - start]
                response = z[:, i] @ delta
                silent = z[mask, i] @ delta[mask]
                item.update(
                    state="screened",
                    inactive_effect=abs(silent) / peak,
                    active_effect=abs(response - silent) / peak,
                    estimate=abs(fixed[a] + response) / peak,
                    estimate_local=abs(fixed[a] + response) / local,
                    response_re=response.real,
                    response_im=response.imag,
                )
    return results


def one(key):
    import numpy as np
    from scipy.linalg import solve

    import observer
    import worker
    from extract import fields
    from field_balance import gradient

    search_id = key
    if key in EXTRA:
        from coarse_windows import fixture

        fixture()
        key = search_id.rsplit("-", 1)[0]
    origin = RAW / (key + "-lu")
    folder = ROOT / search_id
    mode, angles = CASES[search_id]
    old = read(origin / "worker.json")
    job = dict(old["job"], sources=[])
    setup(check(setup_job(job)))
    folder.mkdir(exist_ok=False)
    dump(folder / "job.json", dict(job=job))
    dense = observer.dense
    reference = fields(origin.name)[:, 1]
    peak = max(abs(reference))
    info = []
    rhs = []

    def inspect(place, spec, f, b, y, event):
        dense(place, spec, f, b, y, event)
        if event["pol"] != "HH":
            return
        idx = event["index"]
        batch = np.load(RAW / (key + "-" + mode + "-auto") / f"{idx}-b.npy", allow_pickle=False)
        assert np.array_equal(b, batch)
        rhs.append(batch)
        if event["start"] == 0:
            return
        parent = sys._getframe(2)
        try:
            assert parent.f_code.co_name == "_solve_fields" and parent.f_locals["factor"] is f
            gradients = np.column_stack([gradient(parent.f_locals, a, len(b), f) for a in angles])
        finally:
            del parent
        z = solve(f.a.T, gradients, assume_a="gen")
        residual = f.a.T @ z - gradients
        norm = np.max(abs(f.a).sum(0))
        for i, a in enumerate(angles):
            eta = max(abs(residual[:, i])) / (norm * max(abs(z[:, i])) + max(abs(gradients[:, i])))
            assert eta <= 1e-12
            # Verify the observable against the complete saved support vector.
            label = key + "-" + mode + "-qr"
            x = np.load(RAW / label / f"{2 + int(a >= 256)}-x.npy", mmap_mode="r", allow_pickle=False)
            gap = abs(gradients[:, i] @ x[:, a % 256] - fields(label)[a, 1]) / peak
            assert gap < 2e-13
        assert len(rhs) == 2
        info.extend(screen(key, mode, angles, np.column_stack(rhs), z, f.checkpoint))

    with patch.object(observer, "dense", inspect):
        worker.main(folder)
    new = read(folder / "worker.json")
    assert old["field_sha"] == new["field_sha"]
    for u, v in zip(old["batches"], new["batches"], strict=True):
        assert all(u[k] == v[k] for k in ("mesh", "rhs", "solution", "lu_equilibrated", "lu_physical"))
    assert info
    for row in info:
        row["key"] = search_id
    dump(folder / "probe.json", info)


def run():
    results = []
    for key in CASES:
        folder = ROOT / key
        if not (folder / "probe.json").exists():
            tmp = ROOT / "tmp"
            tmp.mkdir(parents=True, exist_ok=True)
            parent = key.rsplit("-", 1)[0] if key in EXTRA else key
            j = read(RAW / (parent + "-lu") / "done.json")["job"]
            env = environment(j["threads"], j["mode"], j["path"])
            env.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", key],
                env=env,
                cwd=setup_job(j) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
        rows = read(folder / "probe.json")
        results.extend(rows)
        usable = [r for r in rows if r["state"] == "screened"]
        print(
            key,
            len(rows),
            len(usable),
            sorted((r["estimate_local"], r["start"], r["width"], r["angle"]) for r in usable)[:3],
        )
    write("tests/window_screen", results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    from coarse_windows import BOUNDARY, SELECTION

    cli.add_argument("--one")
    cli.add_argument("--coarse", action="store_true")
    cli.add_argument("--boundary", action="store_true")
    args = cli.parse_args()
    need = args.one and args.one not in CASES
    EXTRA = read(SELECTION) if args.coarse or args.boundary or need else {}
    if args.boundary or (need and args.one not in EXTRA):
        EXTRA.update(read(BOUNDARY))
    CASES.update(EXTRA)
    if args.one:
        assert args.one in CASES
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
