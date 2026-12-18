"""Compensated check of a near-limit P1 refinement crossing.

The public solver is unchanged. These alternate sums quantify sensitivity to
accumulation in the audit. They do not replace the original acceptance data.
"""

import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from tables import write

ROOT = RAW / "mesh-precision"
KEY = "dense640"
SOURCE = RAW / (KEY + "-lu")
TARGETS = {"w-qr": (119, 120, 130, 140, 141), "w-off": (130,), "t-qr": (130,)}


def one():
    import math

    import numpy as np

    import compensated as acc
    import observer
    import worker
    from metrics import fetch, fingerprint

    dest = ROOT / KEY
    old = read(SOURCE / "worker.json")
    job = dict(old["job"], sources=[])
    assert job["storage"] == "memory" and job["degree"] == 1
    setup(check(setup_job(job)))
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=job))
    dense = observer.dense
    report = []

    def instrument(folder, spec, f, b, y, event):
        dense(folder, spec, f, b, y, event)
        if event["start"] != 0 or event["pol"] != "HH":
            return
        idx = event["index"]
        assert idx == 2 and event["count"] == 256
        rows, cols, norm = f._condition_scaling
        mark = fingerprint(f.a)
        for variant, angles in TARGETS.items():
            label = KEY + "-" + variant
            capture = RAW / label
            saved = read(capture / "worker.json")["batches"][idx]
            assert saved["mesh"] == event["mesh"] and saved["rhs"] == event["rhs"]
            xs = fetch(capture, saved, "x")
            rs = fetch(capture, saved, "r")
            with np.load(SOURCE / f"comparison-{label}-{idx}.npz", allow_pickle=False) as original:
                for angle in angles:
                    x = xs[:, angle]
                    rhs = b[:, angle]
                    retained = rs[:, angle]
                    r = acc.residual(f.a, x, rhs, f.checkpoint)
                    weighted = abs(r) / rows
                    den = norm * math.fsum(abs(x) * cols) + math.fsum(abs(rhs) / rows)
                    num = math.fsum(weighted)
                    i = int(weighted.argmax())
                    inactive = rhs == 0
                    top = int(np.searchsorted(np.cumsum(np.sort(weighted)[::-1]), num * 0.5)) + 1
                    first = f.a[i, :]
                    assert abs(acc.decimal_difference(rhs[i], first, x) - r[i]) / den / rows[i] < 1e-27
                    assert abs(den / original["e_den"][angle] - 1) < 1e-13
                    assert fingerprint(f.a) == mark
                    tag = f"{label}-{angle}"
                    np.savez(
                        dest / (tag + ".npz"),
                        row=first,
                        x=x,
                        b=rhs,
                        r=r,
                        retained=retained,
                        Drow=rows,
                        Dcol=cols,
                    )
                    out = dict(
                        tag=tag,
                        reference=SOURCE.name,
                        run=label,
                        mesh=event["mesh"],
                        matrix=mark,
                        pol="HH",
                        angle=angle,
                        n=len(r),
                        row_index=i,
                        norm=norm,
                        original=original["equilibrated"][angle],
                        original_retained=original["retained_e"][angle],
                        denominator=den,
                        compensated=num / den,
                        operator=math.fsum(abs(r - retained) / rows) / den,
                        retained=math.fsum(abs(retained) / rows) / den,
                        inactive=math.fsum(weighted[inactive]) / den,
                        peak_row=float(weighted[i] / den),
                        rows_for_half=top,
                        zero_rows=int(inactive.sum()),
                    )
                    report.append(out)
                    print(
                        tag,
                        format(out["original"], ".9g"),
                        format(out["compensated"], ".9g"),
                        top,
                        flush=True,
                    )

    with patch.object(observer, "dense", instrument):
        worker.main(dest)
    new = read(dest / "worker.json")
    assert old["field_sha"] == new["field_sha"] and len(report) == sum(map(len, TARGETS.values()))
    for u, v in zip(old["batches"], new["batches"], strict=True):
        assert all(u[k] == v[k] for k in ("mesh", "rhs", "solution", "lu_physical", "lu_equilibrated"))
    dump(dest / "precision.json", report)


def run():
    import numpy as np

    dest = ROOT / KEY
    if not (dest / "precision.json").exists():
        tmp = ROOT / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        job = read(SOURCE / "worker.json")["job"]
        env = environment(job["threads"], job["mode"], job["path"])
        env.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
        subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--one"],
            env=env,
            cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
            check=True,
        )
    rows = read(dest / "precision.json")
    for r in rows:
        with np.load(dest / (r["tag"] + ".npz"), allow_pickle=False) as arrays:
            v = dict(arrays)
        records = []
        for i in range(r["n"]):
            item = dict(index=i, Drow=v["Drow"][i], Dcol=v["Dcol"][i])
            for k in ("row", "x", "b", "r", "retained"):
                item[k + "_re"] = v[k][i].real
                item[k + "_im"] = v[k][i].imag
            records.append(item)
        write("refinement/" + r["tag"], records, zipped=True)
    write("refinement/probes", rows)


if __name__ == "__main__":
    if "--one" in sys.argv:
        one()
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
