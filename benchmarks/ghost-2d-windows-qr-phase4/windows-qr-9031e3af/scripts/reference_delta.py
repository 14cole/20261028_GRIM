"""Resolve changing LU references into matrix, solve and output contributions.

This second diagnostic reassembles both dense systems. It never returns a
modified vector or operator to the solver. Only the response identity below
compares stored vectors from the two different reference computations.
"""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from reference_probe import ANGLES, CASES, SMALL, SMALL_ANGLES
from reference_probe import ROOT as PRIOR
from tables import write

ROOT = RAW / "assembly-delta"


def decompose(f, a4, pol, angle, dest, inputs, stats):
    import numpy as np

    import compensated as acc

    name = f"{pol}-{angle}"
    j4, j1 = (inputs[k, pol, angle] for k in CASES)

    def vectors(k):
        with np.load(PRIOR / k / (k + "-" + name + ".npz"), allow_pickle=False) as v:
            return dict(v)

    v4, v1 = map(vectors, CASES)
    assert np.array_equal(v4["b"], v1["b"]) and np.array_equal(v4["l"], v1["l"])
    assert j1["mesh"] == j4["mesh"]
    a1 = f.a
    d = np.zeros(len(a1), complex)
    ids = np.array(stats["affected"], dtype=int)
    for k in range(0, len(ids), 64):
        i = ids[k : k + 64]
        diff = a4[i, :] - a1[i, :]
        d[i] = -acc.residual(diff, v4["y"], np.zeros(len(i), complex), f.checkpoint)
    z = v1["z"]
    q = acc.residual(a1.T, z, v1["l"], f.checkpoint)
    peak = j4["peak"]

    def field(j):
        return complex(j["original_re"], j["original_im"])

    actual = field(j1) - field(j4)
    delta = v1["y"] - v4["y"]
    reproj = acc.dot(v1["l"], delta)
    matrix = acc.dot(z, d)
    rounding = acc.dot(z, v4["r"] - v1["r"])
    dual = acc.dot(q, delta)
    projection = actual - reproj
    closure = reproj - (matrix + rounding + dual)
    assert abs(closure) / peak < 1e-20, (closure, peak)
    row = int(abs(z * d).argmax())
    a, b = a1[row, :], a4[row, :]
    np.savez(dest / (name + ".npz"), d=d, q=q, a1=a, a4=b)
    record = dict(
        case=name,
        pol=pol,
        angle=angle,
        mesh=j1["mesh"],
        row=row,
        n=len(a1),
        peak=peak,
        matrix1=j1["matrix"],
        matrix4=j4["matrix"],
        **{k: v for k, v in stats.items() if k != "affected"},
    )
    for k, v in (
        ("change", actual),
        ("projection", projection),
        ("assembly", matrix),
        ("rounding", rounding),
        ("dual", dual),
        ("closure", closure),
    ):
        record[k] = float(abs(v) / peak)
        record[k + "_re"] = float(v.real)
        record[k + "_im"] = float(v.imag)
    print(
        name,
        "assembly",
        record["assembly"],
        "rounding",
        record["rounding"],
        "closure",
        record["closure"],
        flush=True,
    )
    return record


OUTPUT = "roundoff/"


def one(key):
    import numpy as np

    import observer
    import worker
    from metrics import fingerprint

    inputs = {
        (k, v["pol"], v["angle"]): v
        for k in CASES
        for v in read(PRIOR / k / "sensitivity.json")["measurements"]
    }
    old = read(PRIOR / key / "worker.json")
    job = old["job"]
    assert not job["sources"] and job["storage"] == "memory" and job["degree"] == 3
    setup(check(setup_job(job)))
    dest = ROOT / key
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=job))
    dense = observer.dense
    output = []

    def inspect(folder, spec, f, b, y, event):
        dense(folder, spec, f, b, y, event)
        p = event["pol"]
        start = event["start"]
        selected = [a for a in ANGLES.get(p, ()) if start <= a < start + event["count"]]
        if not selected:
            return
        j = inputs[key, p, ANGLES[p][0]]
        assert fingerprint(f.a) == j["matrix"] and event["mesh"] == j["mesh"]
        for angle in selected:
            with np.load(
                PRIOR / key / (inputs[key, p, angle]["tag"] + ".npz"), allow_pickle=False
            ) as v:
                assert np.array_equal(y[:, angle - start], v["y"])
                assert np.array_equal(b[:, angle - start], v["b"])
        saved = ROOT / CASES[0] / (p + ".npy")
        if job["threads"] == 4:
            if start == 0:
                np.save(saved, f.a, allow_pickle=False)
            else:
                assert fingerprint(np.load(saved, mmap_mode="r", allow_pickle=False)) == j["matrix"]
            return
        a4 = np.load(saved, mmap_mode="r", allow_pickle=False)
        assert fingerprint(a4) == inputs[CASES[0], p, ANGLES[p][0]]["matrix"]
        affected = []
        count = 0
        biggest = 0
        norm = 0
        for u in range(0, len(a4), 128):
            f.checkpoint()
            r = slice(u, u + 128)
            difference = abs(a4[r, :] - f.a[r, :])
            count += int(np.count_nonzero(difference))
            affected.extend((u + np.where(difference.any(1))[0]).tolist())
            biggest = max(biggest, float(difference.max()))
            norm = max(norm, float(difference.sum(1).max()))
        stats = dict(
            affected=affected,
            changed=count,
            changed_rows=len(affected),
            largest_entry=biggest,
            difference_inf=norm,
            relative_inf=norm / float(f.matrix_inf),
        )
        for angle in selected:
            output.append(decompose(f, a4, p, angle, dest, inputs, stats))
        assert fingerprint(f.a) == j["matrix"]

    with patch.object(observer, "dense", inspect):
        worker.main(dest)
    new = read(dest / "worker.json")
    assert new["field_sha"] == old["field_sha"]
    for a, b in zip(old["batches"], new["batches"], strict=True):
        assert all(a[k] == b[k] for k in ("solution", "mesh", "rhs", "lu_physical", "lu_equilibrated"))
    assert len(output) == (0 if job["threads"] == 4 else sum(map(len, ANGLES.values())))
    dump(dest / "delta.json", dict(cases=output))


def run():
    import numpy as np

    for key in CASES:
        dest = ROOT / key
        if not (dest / "delta.json").is_file():
            tmp = ROOT / "tmp"
            tmp.mkdir(parents=True, exist_ok=True)
            job = read(PRIOR / key / "worker.json")["job"]
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", key],
                env=env,
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
    summary = read(dest / "delta.json")["cases"]
    write(OUTPUT + "delta", summary)
    for record in summary:
        lines = []
        with np.load(dest / (record["case"] + ".npz"), allow_pickle=False) as v:
            vectors = dict(v)
        for i in range(record["n"]):
            line = dict(index=i)
            for k, a in vectors.items():
                line[k + "_re"] = a[i].real
                line[k + "_im"] = a[i].imag
            lines.append(line)
        write(OUTPUT + "delta-" + record["case"], lines, zipped=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--one", choices=CASES + SMALL)
    cli.add_argument("--coarse", action="store_true")
    args = cli.parse_args()
    if args.coarse or args.one in SMALL:
        CASES = SMALL
        ANGLES = SMALL_ANGLES
        OUTPUT = "roundoff56/"
    if args.one:
        if args.one in SMALL:
            from coarse_windows import fixture

            fixture()
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
