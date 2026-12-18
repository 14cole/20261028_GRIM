"""Resolve a fixed failed row by retained H-matrix block, with one solve per fit."""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import LIMIT, RAW, check, dump, environment, read, setup, setup_job
from tables import write

KEY = "coatSkewP3"
PROBE = RAW / "row-blocks"
NAMES = [KEY + "-" + v + "-qr" for v in "stw"]


def one(name):
    import numpy as np

    import observer
    import worker
    from metrics import fetch

    assert Path(worker.__file__).parent == Path(__file__).parent
    root = RAW / name
    orig = read(root / "worker.json")
    job = orig["job"]
    tree = check(setup_job(job))
    setup(tree)
    dest = PROBE / name
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=job))
    records = []
    slices = []
    probes = []
    proof = RAW / "row-check" / (KEY + "-lu")
    ref = read(proof / "proof.json")["identities"][-1]
    with np.load(proof / (ref["run"] + ".npz"), allow_pickle=False) as w:
        exact = w["a"].copy()
        rhs = w["b"].copy()
    assert ref["angle"] == 205 and ref["n"] == len(exact) and ref["run"] == KEY + "-w-qr"

    def trace(f, r):
        a = f.a
        n = len(exact)
        idx = ref["peak_row"]
        angle = ref["angle"]
        stamp = id(a), a.tolerance
        assert r["mesh"] == ref["mesh"] == orig["batches"][2]["mesh"] and r["rhs"] == ref["rhs"]
        assert r["before"] == stamp[1] == orig["batches"][2]["before"] == orig["batches"][2]["after"]
        vals = fetch(root, orig["batches"][2], "x")[:, angle]
        assert np.array_equal(fetch(root, orig["batches"][2], "b")[:, angle], rhs)
        retained = fetch(root, orig["batches"][2], "r")[idx, angle]
        den = ref["matrix_inf"] * abs(vals).max() + abs(rhs).max()
        f.checkpoint()
        a.verify_integrity("isolated row decomposition")
        row = a.get(np.array([idx]), np.arange(n))[0]
        assert np.isfinite(row).all()
        p = int(a.position[idx])
        assert a.order[p] == idx
        leaves = np.flatnonzero(a.tree.left < 0)
        leaf = int(leaves[np.logical_and(a.tree.start[leaves] <= p, p < a.tree.stop[leaves])].item())
        size = int(a.tree.stop[leaf] - a.tree.start[leaf])
        m = len(a.sample_rows)
        assert m >= len(leaves)
        # One uniform choice in its leaf, then uniform additional unoccupied choices.
        miss = (1 - 1 / size) * (1 - (m - len(leaves)) / (n - len(leaves)))
        err = row - exact
        # Evaluate the dense row separately on every delivered column. Keep the
        # current operator, its two denominators and all actual sample sets frozen.
        block0 = orig["batches"][2]
        x0 = fetch(root, block0, "x")
        b0 = fetch(root, block0, "b")
        scales, scale_den = f._dimensionless_denominator(x0, b0)
        norm_den = a.operator_norm * abs(x0).max(axis=0) + abs(b0).max(axis=0)
        row_num = abs(exact[None, a.order] @ x0[a.order] - b0[idx : idx + 1])[0]
        proxy_p = row_num / norm_den
        proxy_d = row_num * scales[idx] / scale_den
        assert np.isfinite(proxy_p).all() and np.isfinite(proxy_d).all()
        for j in range(len(row_num)):
            probes.append(
                dict(
                    run=name,
                    index=idx,
                    angle=block0["start"] + j,
                    abs_row_residual=float(row_num[j]),
                    physical_den=float(norm_den[j]),
                    scaled_den=float(scale_den[j]),
                    row_scale=float(scales[idx]),
                    physical=float(proxy_p[j]),
                    dimensionless=float(proxy_d[j]),
                    combined=float(max(proxy_p[j], proxy_d[j])),
                    over=int(max(proxy_p[j], proxy_d[j]) > LIMIT),
                )
            )
        f.checkpoint()
        contributing = err * vals
        covered = np.zeros(n, int)
        group = np.full(n, -1)
        total = 0j
        for index, (block, _, _) in enumerate(a._blocks(np.array([p]))):
            f.checkpoint()
            ids = a.order[block.columns]
            assert not np.any(covered[ids])
            covered[ids] += 1
            group[ids] = index
            v = contributing[ids].sum()
            total += v
            slices.append(
                dict(
                    run=name,
                    block=index,
                    kind=("near", "low-rank", "dense-far")[block.kind],
                    level=int(a.tree.level[block.row]),
                    cluster=int(block.row),
                    rank=block.rank,
                    rows=int(block.stop - block.start),
                    ncols=len(ids),
                    l1=float(abs(err[ids]).sum()),
                    peak=float(abs(err[ids]).max()),
                    relative_l1=float(abs(err[ids]).sum() / max(abs(exact[ids]).sum(), 1e-300)),
                    action_re=float(v.real),
                    action_im=float(v.imag),
                    P=float(abs(v) / den),
                    abs_sum_P=float(abs(contributing[ids]).sum() / den),
                )
            )
        assert np.all(covered == 1)
        assert stamp == (id(f.a), f.a.tolerance)
        action = rhs[idx] - exact @ vals
        closure = action - (total + retained)
        a.verify_integrity("isolated row decomposition end")
        info = dict(
            run=name,
            row=idx,
            angle=angle,
            mesh=r["mesh"],
            n=n,
            tolerance=stamp[1],
            den=float(den),
            rank=a.evidence["max_rank"],
            leaf=leaf,
            leaf_size=size,
            leaves=len(leaves),
            sample=m,
            miss_probability=miss,
            sample_proxy_exceedances=sum(r["over"] for r in probes),
            sample_proxy_peak=max(r["combined"] for r in probes),
            physical_fit_without_tail=float(abs(err).sum() / a.operator_norm),
            scaled_fit_without_tail=float(
                abs(err)
                @ a.compression_columns[a.position]
                * a.compression_rows[p]
                / a.compression_norm
            ),
            retained=float(abs(retained) / den),
            dense=float(abs(action) / den),
            operator=float(abs(total) / den),
            closure=float(abs(closure) / den),
            abs_sum=float(abs(contributing).sum() / den),
            row_relative_l1=float(abs(err).sum() / abs(exact).sum()),
            coefficient_delta=float(abs(err).max()),
            biggest_term=int(abs(contributing).argmax()),
            top_block=max(slices, key=lambda v: v["P"])["block"],
        )
        records.append(info)
        np.savez(dest / "line.npz", retained=row, exact=exact, x=vals, block=group)

    class Probe(observer.Observe):
        def run_sweep(self, f, b, args, kw, row):
            if row["index"] == 2:
                trace(f, row)
            return super().run_sweep(f, b, args, kw, row)

    with patch.object(observer, "Observe", Probe):
        worker.main(dest)
    repeat = read(dest / "worker.json")
    assert repeat["field_sha"] == orig["field_sha"] and len(records) == 1
    for a, b in zip(orig["batches"], repeat["batches"], strict=True):
        assert all(a[k] == b[k] for k in ("before", "after", "rhs", "solution", "mesh", "retained_r"))
    dump(dest / "trace.json", dict(row=records[0], slices=slices, probes=probes, exact=True))
    print(name, "row 2842 decomposition", records[0]["operator"], records[0]["closure"], flush=True)


def main():
    import numpy as np

    rows = []
    segments = []
    evaluated = []
    for name in NAMES:
        dest = PROBE / name
        if not (dest / "trace.json").is_file():
            temp = PROBE / "tmp"
            temp.mkdir(parents=True, exist_ok=True)
            job = read(RAW / name / "done.json")["job"]
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", name],
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
                env=env,
                check=True,
            )
        data = read(dest / "trace.json")
        assert data["exact"]
        rows.append(data["row"])
        segments.extend(data["slices"])
        evaluated.extend(data["probes"])
        with np.load(dest / "line.npz", allow_pickle=False) as v:
            line = dict(v)
        cols = []
        for idx, g in enumerate(line["block"]):
            record = dict(index=idx, block=g)
            for k in ("retained", "exact", "x"):
                record[k + "_re"] = line[k][idx].real
                record[k + "_im"] = line[k][idx].imag
            cols.append(record)
        write("row_check/blocks-" + name, cols, zipped=True)
    write("row_check/slices", segments)
    write("row_check/by_fit", rows)
    write("row_check/fixed_norm_probe", evaluated, zipped=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--one")
    args = cli.parse_args()
    if args.one:
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            main()
