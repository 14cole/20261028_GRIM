"""Algebraic controls for the tile validator. The two adversarial residuals are injected."""

# ruff: noqa: E402
import hashlib
import threading
from checks import context
from config import dump, LIMIT

out, job = context()

import numpy as np
from scipy import sparse
from ghost_backend.compressed.operator import (
    StreamedOperator,
    validation_capacity,
    validation_bytes,
)
from ghost_backend.compressed.polarization_cache import SpooledOperator
from ghost_backend.compressed.factor import CompressedFactor
from ghost_backend.compressed.projection import project_operator
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.options import execution_scope

gen = np.random.default_rng(275909)
results = []


def note(test, **kw):
    results.append(dict(test=test, **kw))


def rejects(test, kind, fn):
    try:
        fn()
    except kind as err:
        note(test, exception=type(err).__name__, message=str(err)[:180])
    else:
        raise AssertionError(test + " was not rejected")


class Oracle:
    def __init__(self, matrix):
        self.a = matrix
        self.n = len(matrix)
        self.entries = self.calls = self.dropped_routes = 0
        self.lock = threading.Lock()

    def get_with_error(self, rows, cols):
        z = self.a[np.ix_(rows, cols)]
        with self.lock:
            self.entries += z.size
            self.calls += 1
        return z, np.zeros(z.shape)


def exact(a, x, b):
    rows = np.max(abs(a), axis=1)
    cols = np.max(abs(a) / rows[:, None], axis=0)
    scale = np.linalg.norm(a / rows[:, None] / cols[None, :], 1)
    residual = a @ x - b
    p = np.max(abs(residual), axis=0) / (
        np.linalg.norm(a, np.inf) * np.max(abs(x), axis=0) + np.max(abs(b), axis=0)
    )
    e = np.sum(abs(residual) / rows[:, None], axis=0) / (
        scale * np.sum(abs(x) * cols[:, None], axis=0)
        + np.sum(abs(b) / rows[:, None], axis=0)
    )
    return p, e


def sampled(op, x, b):
    # Derive both coordinate scales from the actual dense expansion of the retained matrix.
    z = op.get(np.arange(len(op)), np.arange(len(op)))
    d = np.max(abs(z), axis=1)
    c = np.max(abs(z) / d[:, None], axis=0)
    ids, values, err = op.validation
    scaled = values / d[ids, None] / c[None, :]
    cweight = np.linalg.norm(scaled, 1)
    rhs = b[ids] / d[ids, None]
    num = abs(values @ x - b[ids]) + err[:, None] * abs(x).max(axis=0)
    return np.linalg.norm(num / d[ids, None], axis=0) / (
        cweight * np.linalg.norm(x * c[:, None], axis=0, ord=1)
        + np.linalg.norm(rhs, ord=1, axis=0)
    )


def inspect(label, op, ref, projected=False):
    n = len(op)
    op.verify_integrity("diagnostic entry")
    ids, values, tail = op.validation
    assert 0 < len(ids) <= validation_capacity(n)
    assert (ids.nbytes + values.nbytes + tail.nbytes) == len(ids) * (16 * n + 16)
    delta = np.max(abs(ref[ids] - values))
    if not projected:
        assert np.array_equal(ref[ids], values)
    assert delta <= 1e-13 and not np.any(tail)
    x = gen.normal(size=(n, 13)) + 1j * gen.normal(size=(n, 13))
    b = ref @ x
    f = CompressedFactor(op)
    native = f._tile_sampled_errors(x, b)
    assert native.max() <= LIMIT
    b[ids[0], 1::2] += 1e-7 + 2e-7j
    native = f._tile_sampled_errors(x, b)
    indep = sampled(op, x, b)
    assert np.array_equal(native > LIMIT, indep > LIMIT)
    assert int((native > LIMIT).sum()) == 6
    assert np.allclose(native, indep, rtol=2e-6, atol=1e-15)
    note(
        label,
        n=n,
        rows=len(ids),
        row_sha=hashlib.sha256(values.tobytes()).hexdigest(),
        retained=op.bytes,
        sample_bytes=len(ids) * (16 * n + 16),
        projected=projected,
        exact_row_peak=delta,
        sample_check_delta=np.max(abs(indep - native)),
        detected_columns=np.flatnonzero(native > LIMIT).tolist(),
        metadata=op.evidence,
    )
    for offset, array in enumerate((ids, values, tail)):
        original = array.flat[0]
        array.flat[0] += 1
        try:
            rejects(
                label + "-integrity-" + str(offset),
                OperatorIntegrityError,
                lambda: op.verify_integrity("test"),
            )
        finally:
            array.flat[0] = original
        op.verify_integrity("restored")
    return f


def synthetic():
    n = 512
    y = np.column_stack((np.linspace(0, 1, n), np.sin(np.arange(n) / 27.0)))
    z = gen.normal(size=(n, 3)) @ gen.normal(size=(3, n))
    a = np.eye(n) + (5.0e-4 + 2e-4j) * z / n
    op = StreamedOperator(Oracle(a), y, tile=64)
    f = inspect("resident", op, a)
    ids, _, _ = op.validation
    outside = sorted(set(range(n)) - set(ids))
    x = np.zeros((n, 2), complex)
    x[outside[-1], :] = 1
    b = a @ x
    b[ids[0], 0] += 1.45e-12
    b[outside[0], 1] += 1.0e-9
    p, e = exact(a, x, b)
    checked, sample = f.reconstruction_errors(x, b, op @ x - b)
    assert p[0] <= LIMIT and e[0] <= LIMIT and sample[0] > LIMIT
    assert sample[1] <= LIMIT and p[1] > LIMIT and e[1] > LIMIT
    assert np.all(checked > LIMIT)
    note(
        "sample-scope",
        sampled_row=int(ids[0]),
        unsampled_row=int(outside[0]),
        excited=int(outside[-1]),
        physical=p.tolist(),
        equilibrated=e.tolist(),
        sampled=sample.tolist(),
        combined=checked.tolist(),
    )
    rejects(
        "cap-1",
        MemoryError,
        lambda: StreamedOperator(Oracle(a), y, tile=64, budget=op.bytes - 1),
    )
    bounded = StreamedOperator(Oracle(a), y, tile=64, budget=op.bytes)
    assert bounded.bytes == op.bytes
    note("cap-equal", bytes=bounded.bytes)
    coarse = n // 2
    prolong = sparse.csc_matrix(
        (np.tile([0.8, 0.6], coarse), (np.arange(n), np.arange(n) // 2)),
        shape=(n, coarse),
    )
    for disk in (False, True):
        proj = project_operator(
            op,
            prolong,
            y[::2],
            128 * 1024**2,
            tile=32,
            spool_directory=out / "scratch" if disk else None,
        )
        if disk:
            proj.load()
        projected = prolong.T @ op.get(np.arange(n), np.arange(n)) @ prolong
        inspect(
            "projected-" + ("disk" if disk else "memory"),
            proj,
            np.asarray(projected),
            True,
        )
    for fault in ("none", "checksum", "tail", "cap"):
        obj = SpooledOperator(Oracle(a), y, tile=64, directory=out / "scratch")
        path = obj.path
        try:
            if fault == "checksum":
                obj.file.flush()
                obj.file.seek(5)
                b = obj.file.read(1)
                obj.file.seek(5)
                obj.file.write(bytes([b[0] ^ 1]))
                obj.file.flush()
                rejects("spool-payload", OSError, obj.load)
            elif fault == "tail":
                obj.validation[2][0] += 1.0e-9
                rejects("spool-sample", OperatorIntegrityError, obj.load)
            elif fault == "cap":
                obj.reload_storage_budget = obj.bytes - 1
                rejects("spool-budget", MemoryError, obj.load)
            else:
                obj.load()
                inspect("spooled", obj, a)
            assert not path.exists() and obj.file is None
        finally:
            obj.close()
    dense = gen.standard_normal((128, 128)).astype(complex) + np.eye(128) * 100
    packed = StreamedOperator(Oracle(dense), y[:128], tile=32)
    assert packed.validation is None and packed.evidence["validation_rows"] == 0
    note("full-rank-tiles", rows=0, compressed=packed.evidence["compressed_tiles"])
    for n in (1, 7, 8, 9, 511, 512, 1024, 2048, 5832, 12288, 131072, 2097152):
        capacity = validation_capacity(n)
        cost = validation_bytes(n)
        assert (
            0 <= cost <= 32 * 1024**2
            and capacity <= min((n + 7) // 8, 256)
            and cost == capacity * 16 * (n + 1)
        )
        note("formula", n=n, capacity=capacity, bytes=cost)


with execution_scope(
    dict(assembly_threads=job["threads"], blas_threads=job["threads"]), limit_blas=True
):
    synthetic()
dump(out / "result.json", results)
print(len(results), "tile controls passed")
