"""Locate a confirmed all-row physical violation and rebuild the original row sample.

Original native seeds are read from finished records only. No seed, operator,
check or acceptance decision in any live solve is changed.
"""

import argparse
import hashlib
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import LIMIT, RAW, check, dump, environment, read, setup, setup_job
from decimal_row import replay
from tables import write

PROOF = RAW / "row-check"
KEY = "coatSkewP3"
RUNS = [KEY + "-" + v for v in ("w-off", "w-auto", "w-qr")]


def capture(name):
    import numpy as np

    import observer
    import worker
    from metrics import fetch

    prior = RAW / name
    dest = PROOF / name
    orig = read(prior / "worker.json")
    j = orig["job"].copy()
    lu = j["profile"] == "lu"
    if lu:
        j["sources"] = []
    base = check(setup_job(j))
    assert Path(worker.__file__).parent == Path(__file__).parent
    setup(base)
    from ghost_backend.compressed.hmatrix import _validation_rows

    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=j))
    records = []
    info = []
    samples = []
    parent = observer.dense

    def sample(f, event):
        a = f.a
        assert event["index"] == 2 and event["pol"] == "HH"
        assert event["mesh"] == orig["batches"][2]["mesh"]
        assert f.a.tolerance == orig["batches"][2]["before"]

        def recover(seed):
            return _validation_rows(a.tree, len(a.sample_rows), np.random.default_rng(seed))

        assert np.array_equal(recover(a.validation_seed), a.sample_rows)
        for label in RUNS:
            h = read(RAW / label / "meta.json")["channel_metadata"]["HH"]["compressed_factors"][0][
                "compressed"
            ]
            assert h["tolerance"] == f.a.tolerance
            for k in (
                "sampled_rows",
                "max_rank",
                "geometry_coefficients",
                "retained_bytes",
                "unknowns",
                "experiment",
            ):
                assert h[k] == a.evidence[k], k
            ids = recover(h["validation_seed"])
            assert len(ids) == h["sampled_rows"]
            assert h["validation_sampling"] == "stratified_random"
            samples.append(
                dict(
                    run=label,
                    seed=h["validation_seed"],
                    rows=a.order[ids].tolist(),
                    order_sha256=hashlib.sha256(a.order.astype("<i8").tobytes()).hexdigest(),
                    replay_seed=int(a.validation_seed),
                    replay_indices_verified=True,
                )
            )

    class Probe(observer.Observe):
        def run_sweep(self, f, b, args, kw, row):
            if not lu and row["index"] == 2:
                sample(f, row)
            return super().run_sweep(f, b, args, kw, row)

    def examine(root, job, f, b, y, event):
        parent(root, job, f, b, y, event)
        if event["pol"] != "HH" or event["start"] != 0:
            return
        assert event["index"] == 2 and event["count"] == 256
        matrix = f.a
        norms = np.empty(len(matrix))
        for i in range(0, len(matrix), 32):
            f.checkpoint()
            norms[i : i + 32] = abs(matrix[i : i + 32]).sum(1)
        normrow = int(norms.argmax())
        assert abs(norms[normrow] / f.matrix_inf - 1) < 2e-12
        for label in RUNS:
            data = RAW / label
            w = read(data / "worker.json")
            block = w["batches"][2]
            assert block["mesh"] == event["mesh"]
            assert read(data / "input.json") == read(root / "input.json")
            assert np.array_equal(fetch(data, block, "b"), b)
            x = fetch(data, block, "x")
            retained = fetch(data, block, "r")
            u = next(
                t for t in read(PROOF / (KEY + "-w-qr") / "proof.json")["samples"] if t["run"] == label
            )
            idx = np.array(u["rows"])
            assert len(set(idx)) == len(idx)
            with np.load(prior / f"comparison-{label}-2.npz", allow_pickle=False) as arrays:
                p = arrays["physical"]
                den = arrays["p_den"]
            r = b - matrix @ x
            val = abs(r) / den[None, :]
            ratio = val.max(0)
            np.testing.assert_allclose(ratio, p, rtol=2e-12, atol=0)
            peaks = val.argmax(0)
            sampled = val[idx].max(0)
            hits = val > LIMIT
            targets = [t for t in w["checks"] if t["index"] == 2]
            inactive = np.all(b == 0, axis=1)
            for i in range(len(den)):
                j = int(peaks[i])
                records.append(
                    dict(
                        run=label,
                        angle=i,
                        peak=j,
                        P=float(p[i]),
                        sampled_P=float(sampled[i]),
                        n_rows_hit=int(hits[:, i].sum()),
                        n_sampled_hit=int(hits[idx, i].sum()),
                        peak_unexcited=bool(inactive[j]),
                        peak_sampled=bool(j in idx),
                        live_sampled=targets[0]["sampled"][i] if targets else None,
                        live_checked=targets[0]["checked"][i] if targets else None,
                        retained_peak_row=float(abs(retained[j, i]) / den[i]),
                        operator_peak_row=float(abs(r[j, i] - retained[j, i]) / den[i]),
                        failing_rows=np.flatnonzero(hits[:, i]).tolist(),
                    )
                )
            pos = 205
            peak = int(peaks[pos])
            assert p[pos] > LIMIT
            info.append(
                dict(
                    run=label,
                    mesh=block["mesh"],
                    rhs=block["rhs"],
                    x_sha=block["solution"],
                    n=len(matrix),
                    peak_row=peak,
                    angle=pos,
                    norm_row=normrow,
                    matrix_inf=float(f.matrix_inf),
                    den=float(den[pos]),
                    physical=float(p[pos]),
                    target_re=float(b[peak, pos].real),
                    target_im=float(b[peak, pos].imag),
                )
            )
            np.savez(
                dest / (label + ".npz"),
                a=matrix[peak, :],
                norm=matrix[normrow, :],
                x=x[:, pos],
                b=b[:, pos],
            )
            del x, retained, r, val

    with patch.object(observer, "Observe", Probe), patch.object(observer, "dense", examine):
        worker.main(dest)
    replica = read(dest / "worker.json")
    assert replica["field_sha"] == orig["field_sha"]
    for e, h in zip(orig["batches"], replica["batches"], strict=True):
        assert all(
            e.get(k) == h.get(k) for k in ("rhs", "mesh", "solution", "retained_r", "before", "after")
        )
    assert (len(samples), len(records)) == ((0, 3 * 256) if lu else (3, 0))
    dump(dest / "proof.json", dict(identities=info, batches=records, samples=samples, exact=True))
    print(name, "independent diagnostic replay", flush=True)


def main():
    import numpy as np

    for label in (KEY + "-w-qr", KEY + "-lu"):
        job = read(RAW / label / "done.json")["job"]
        if not (PROOF / label / "proof.json").is_file():
            temp = PROOF / "tmp"
            temp.mkdir(parents=True, exist_ok=True)
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", label],
                env=env,
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
    folder = PROOF / (KEY + "-lu")
    a = read(folder / "proof.json")
    b = read(PROOF / (KEY + "-w-qr") / "proof.json")
    assert a["exact"] and b["exact"]
    write("row_check/identity", a["identities"])
    write("row_check/angles", a["batches"])
    write("row_check/sampled", b["samples"])
    for r in a["identities"]:
        label = r["run"]
        with np.load(folder / (label + ".npz"), allow_pickle=False) as data:
            saved = dict(data)
        cols = []
        for i in range(r["n"]):
            item = dict(index=i)
            for k, t in saved.items():
                item[k + "_re"] = t[i].real
                item[k + "_im"] = t[i].imag
            cols.append(item)
        write("row_check/" + label, cols, zipped=True)
        fails = [z for z in a["batches"] if z["run"] == label and z["P"] > LIMIT]
        print(
            label,
            "missed angles",
            len(fails),
            "rows affected",
            len({v for z in fails for v in z["failing_rows"]}),
            "caught in sample",
            sum(z["n_sampled_hit"] > 0 for z in fails),
        )
    write("row_check/decimal", replay())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--one")
    args = p.parse_args()
    if args.one:
        capture(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            main()
