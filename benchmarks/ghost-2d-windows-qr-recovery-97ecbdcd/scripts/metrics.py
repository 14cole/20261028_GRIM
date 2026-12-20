"""Per-vector full-row audit on the independent dense LU. No compressed factor is reused."""

import hashlib

import numpy as np

from config import LIMIT, RAW, read


def fingerprint(a):
    assert a.dtype == np.complex128 and a.ndim == 2
    if a.flags.c_contiguous or a.flags.f_contiguous:
        layout = "C" if a.flags.c_contiguous else "F"
        obj = hashlib.sha256(memoryview(a if layout == "C" else a.T))
    else:
        layout = "C"
        obj = hashlib.sha256()
        for row in a:
            obj.update(memoryview(np.ascontiguousarray(row)))
    return layout + "-" + obj.hexdigest()


def mesh_hash(mesh):
    h = hashlib.sha256()

    def use(table, dtype):
        a = np.asarray(table, dtype=dtype)
        h.update(str(a.shape).encode())
        h.update(a.tobytes())

    use([n.xy for n in mesh.nodes], "<f8")
    use(
        [
            [e.seg_type, e.ibc_flag, e.pos_mat, e.neg_mat, e.panel_index, *e.node_ids]
            for e in mesh.elements
        ],
        "<i8",
    )
    use(
        [
            [*e.p0, *e.p1, *e.center, *e.tangent, *e.normal, e.length, e.arc_s_center]
            for e in mesh.elements
        ],
        "<f8",
    )
    return h.hexdigest()


def residual_metrics(f, x, b, r):
    p, e = f.backward_errors_by_column(x, b, r)
    assert np.isfinite(p).all() and np.isfinite(e).all()
    return p, e


def independent(f, x, b, r):
    """Direct separate computation of both backward errors in narrow column groups."""
    rows, cols, norm = f._condition_scaling
    assert np.all(rows > 0) and np.all(cols > 0) and norm > 0
    data = np.empty((4, b.shape[1]))
    for first in range(0, x.shape[1], 12):
        f.checkpoint()
        sl = slice(first, first + 12)
        ax, ab, ar = [np.abs(v[:, sl]) for v in (x, b, r)]
        data[:, sl] = [
            ar.max(axis=0),
            f.matrix_inf * ax.max(axis=0) + ab.max(axis=0),
            (ar / rows[:, None]).sum(axis=0),
            norm * (ax * cols[:, None]).sum(axis=0) + (ab / rows[:, None]).sum(axis=0),
        ]
    assert np.isfinite(data).all() and np.all(data[1::2] > 0)
    return data


def fetch(path, event, name):
    value = np.load(path / f"{event['index']}-{name}.npy", mmap_mode="r", allow_pickle=False)
    assert value.shape == (event["n"], event["count"])
    assert fingerprint(value) == event[{"b": "rhs", "x": "solution", "r": "retained_r"}[name]]
    return value


def section(folder, events, p, begin, end):
    # A disk-backed dense LU can split a public batch during memory admission.
    spans = []
    for block in events:
        if block["pol"] != p:
            continue
        i = block["start"]
        j = i + block["count"]
        a, b = max(i, begin), min(j, end)
        if b > a:
            spans.append((a, b, block))
    assert spans[0][0] == begin and spans[-1][1] == end
    assert all(r[1] == s[0] for r, s in zip(spans, spans[1:]))

    def get(which):
        parts = []
        for a, b, e in spans:
            parts.append(fetch(folder, e, which)[:, a - e["start"] : b - e["start"]])
        return parts[0] if len(parts) == 1 else np.column_stack(parts)

    return get("b"), get("x"), get("r")


def compare(f, rhs, x, y, retained):
    f.checkpoint()
    residual = rhs - f.a @ x
    p, e = residual_metrics(f, x, rhs, residual)
    components = independent(f, x, rhs, residual)
    for i, v in enumerate((p, e)):
        alt = components[2 * i] / components[2 * i + 1]
        assert np.isfinite(alt).all() and np.array_equal(alt > LIMIT, v > LIMIT)
        np.testing.assert_allclose(v, alt, rtol=2e-12, atol=0)
    rp, re = residual_metrics(f, x, rhs, retained)
    dp, de = residual_metrics(f, x, rhs, residual - retained)
    l2 = np.empty(len(p))
    for i in range(0, len(p), 8):
        f.checkpoint()
        j = slice(i, i + 8)
        assert np.all(np.linalg.norm(y[:, j], axis=0) > 0)
        l2[j] = np.linalg.norm(x[:, j] - y[:, j], axis=0) / np.linalg.norm(y[:, j], axis=0)
    assert np.isfinite(l2).all()
    return dict(
        physical=p,
        equilibrated=e,
        retained_p=rp,
        retained_e=re,
        operator_p=dp,
        operator_e=de,
        p_num=components[0],
        p_den=components[1],
        e_num=components[2],
        e_den=components[3],
        relative_L2=l2,
    )


def dense(folder, job, f, b, y, event):
    assert event["factor"] == "DenseFactor" and f.lu is not None and f.hierarchical is None
    assert f.mirror is None and f.mixed is None and f._condition_scaling is not None
    event.update(storage=f.event.get("residual_storage", "memory"))
    k = event["index"]
    p, e = residual_metrics(f, y, b, b - f.a @ y)
    assert np.max(p) <= LIMIT and np.max(e) <= LIMIT
    event.update(lu_physical=float(p.max()), lu_equilibrated=float(e.max()))
    np.savez(folder / f"lu-{k}.npz", physical=p, equilibrated=e)
    checks = []
    input_data = read(folder / "input.json")
    for source in job["sources"]:
        root = RAW / source
        r = read(root / "worker.json")
        assert read(root / "input.json") == input_data
        assert r["snapshot"] == input_data["snapshot_sha256"]
        entries = [q for q in r["batches"] if q["pol"] == event["pol"]]
        assert entries and all(q["mesh"] == event["mesh"] and q["n"] == event["n"] for q in entries)
        begin = event["start"]
        bx, x, r0 = section(root, entries, event["pol"], begin, begin + event["count"])
        assert bx.shape == x.shape == r0.shape == y.shape == b.shape
        assert np.array_equal(b, bx), (source, k, np.max(np.abs(b - bx)))
        data = compare(f, b, x, y, r0)
        np.savez(folder / f"comparison-{source}-{k}.npz", **data)
        checks.append(
            dict(
                source=source,
                rhs_exact=True,
                physical=float(max(data["physical"])),
                equilibrated=float(max(data["equilibrated"])),
                p_miss=int((data["physical"] > LIMIT).sum()),
                e_miss=int((data["equilibrated"] > LIMIT).sum()),
            )
        )
        del data, x, bx, r0
    event["checks"] = checks
