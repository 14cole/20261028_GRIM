"""Check all independent HH rows in the sample norm on accepted high-band vectors.

Read-only additions to untimed captures and their independent dense audits.
Both the seed lists and the order map come from the recorded runs.
"""

import numpy as np
from common import OUT, load, write
from experiment import generation

CASES = {"air8", "air9", "air10", "curved9", "air9w128", "air9w192"}
SOURCES = ("stock", "compact", "balance", "refine", "orthogonal", "probe", "twice-refine")


def capture(case, out, f, b, x, rec):
    from ghost_backend.compressed.hmatrix import _validation_rows

    assert type(f).__name__ == "HMatrixFactor" and rec["after"] == generation(f)
    first = rec["start"]
    a = f.a
    n, count = x.shape
    saved = OUT / f"capture-{case}-refine"
    assert load(out / "spec.json") == load(saved / "spec.json")
    old = np.load(saved / "channel-1-x.npy", mmap_mode="r", allow_pickle=False)
    rhs = np.load(saved / "channel-1-b.npy", mmap_mode="r", allow_pickle=False)
    assert old.shape == rhs.shape == (n, 361)
    samples = []
    seeds = []
    total = len(a.sample_rows)
    for mode in SOURCES:
        if mode == "twice-refine":
            seed = a.validation_seed
        else:
            base = OUT / f"capture-{case}-{mode}"
            item = load(base / "meta.json")["compressed_factors"][1]["compressed"]
            assert item["operator"] == "hmatrix" and item["sampled_rows"] == total
            assert item["validation_sampling"] == "stratified_random"
            seed = item["validation_seed"]
        indices = _validation_rows(a.tree, total, np.random.default_rng(seed))
        seeds.append(seed)
        samples.append(a.order[indices])
    assert np.array_equal(samples[-1], a.order[a.sample_rows])
    physical, scaled, live = np.empty((3, count))
    same = np.empty(count, dtype=bool)
    width = max(1, (4 << 20) // (x.itemsize * n))
    for at in range(0, count, width):
        f.checkpoint()
        stop = min(at + width, count)
        sl = slice(at, stop)
        which = slice(first + at, first + stop)
        xx, bb = x[:, sl], b[:, sl]
        assert np.array_equal(bb, rhs[:, which])
        same[sl] = np.all(xx == old[:, which], axis=0)
        rows, scaled[sl] = f._dimensionless_denominator(xx, bb)
        physical[sl] = np.maximum(
            a.operator_norm * np.max(abs(xx), axis=0) + np.max(abs(bb), axis=0), 1e-300
        )
        live[sl] = f.sampled_errors(xx, bb)
    assert all(np.isfinite(v).all() for v in (rows, physical, scaled, live))
    assert np.all(physical > 0) and np.all(scaled > 0)
    assert rec["after"] == generation(f)
    actions = np.full(count, "untouched", dtype="U12")
    events = rec["events"]
    if any(e["name"] == "repaired" for e in events):
        for e in events:
            if e["name"] == "repair":
                actions[e["bad"]] = "first"
            if e["name"] == "second-begin":
                actions[e["indices"]] = "second"
    elif any(e["name"] == "unrecovered" for e in events):
        actions[:] = "full retry"
    else:
        assert any(e["name"] == "checked" and e["caller"] == "solve" for e in events)
    np.savez(
        out / f"hh-norm-{first}.npz",
        physical=physical,
        scaled=scaled,
        rows=rows,
        live=live,
        same=same,
        actions=actions,
        samples=np.array(samples),
        seeds=np.array(seeds),
    )


def audit(case, base, out, sl, residual, physical, equilibrated, checkpoint):
    """Handle different dense and compressed RHS partitions in physical order."""
    dest = out / "hh-metric.json"
    data = load(dest) if dest.exists() else []
    assert len(data) == sl.start
    for file in sorted(base.glob("hh-norm-*.npz"), key=lambda p: int(p.stem.split("-")[-1])):
        first = int(file.stem.split("-")[-1])
        with np.load(file, allow_pickle=False) as z:
            a = max(first, sl.start)
            b = min(sl.stop, first + len(z["physical"]))
            if a >= b:
                continue
            assert a == len(data)
            samples = z["samples"]
            actions = z["actions"]
            same = z["same"]
            live = z["live"]
            rows = z["rows"]
            pd = z["physical"]
            sd = z["scaled"]
            for start in range(a, b, 12):
                checkpoint()
                stop = min(b, start + 12)
                local = slice(start - first, stop - first)
                mag = abs(residual[:, start - sl.start : stop - sl.start])
                ph = mag / pd[local]
                dim = mag * rows[:, None] / sd[local]
                metric = np.maximum(ph, dim)
                assert np.isfinite(metric).all()
                draws = metric[samples].max(axis=1)
                for j, k in enumerate(range(start, stop)):
                    i = k - first
                    row = dict(
                        case=case,
                        angle=k,
                        batch=first,
                        action=str(actions[i]),
                        same_one_step=bool(same[i]),
                        n=len(rows),
                        rows=len(samples[0]),
                        dense_physical=float(physical[k - sl.start]),
                        dense_equilibrated=float(equilibrated[k - sl.start]),
                        sample_physical=float(ph[:, j].max()),
                        sample_dimensionless=float(dim[:, j].max()),
                        all_row_max=float(metric[:, j].max()),
                        worst_row=int(metric[:, j].argmax()),
                        rows_above=int(np.sum(metric[:, j] > 1e-12)),
                        live_sample=float(live[i]),
                    )
                    row.update(
                        {
                            "draw_" + name: float(value)
                            for name, value in zip(SOURCES, draws[:, j], strict=True)
                        }
                    )
                    data.append(row)
    assert len(data) == sl.stop
    write(dest, data)
