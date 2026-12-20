"""Independent exact-support, resource-denial, restart and factor-version tests."""

# ruff: noqa: E402
import hashlib
import warnings
from unittest.mock import patch

from checks import context
from config import dump, LIMIT

out, job = context()

import numpy as np
from ghost_backend.linalg import sweep
from ghost_backend.execution import memory_budget

rng = np.random.default_rng(4401707)
results = []
original = sweep._sweep_qr


def evidence(tag, **fields):
    results.append(dict(test=tag, **fields))


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def arguments(rows, active, cols, order, flaw):
    idx = np.sort(rng.choice(rows, active, replace=False))
    k = min(5, active)
    value = np.zeros((rows * 2, cols + 1), dtype=complex)[::2, 1:]
    if active:
        value[idx] = (
            rng.normal(size=(active, k)) + 1j * rng.normal(size=(active, k))
        ) @ rng.normal(size=(k, cols))
        if flaw == "hidden":
            seen = set(np.linspace(0, cols - 1, 64).astype(int))
            value[idx[-1]] = 0
            value[idx[-1], next(i for i in range(cols) if i not in seen)] = 1j
        elif flaw == "minimum":
            value[idx[0]] = 0
            value[idx[0], -1] = complex(0, np.nextafter(0.0, 1.0))
        elif flaw == "tiny":
            value[idx[-1]] *= 1e-290
        elif flaw == "signed":
            value[idx[0]] = complex(-0.0, -0.0)
    if order != "strides":
        value = np.array(value, order=order)
    true = np.flatnonzero((value.real != 0).any(1) | (value.imag != 0).any(1))
    expected = value[true] if len(true) > 0 else value
    invoked = []
    qr_inputs = []
    refdigest = digest(value)
    lapack = sweep.la.qr

    def observed(a, *args):
        assert np.array_equal(a, expected)
        assert digest(a) == digest(expected)
        invoked.append(a.shape)
        return original(a, *args)

    def checked(a, *args, **kwargs):
        qr_inputs.append(list(a.shape))
        b = expected
        if a.shape[1] != cols:
            assert a.shape[1] == 64
            b = expected[:, np.linspace(0, cols - 1, 64).astype(int)]
        assert np.array_equal(a, b)
        return lapack(a, *args, **kwargs)

    ev = {}
    n = np.linalg.norm(value)
    with (
        patch.object(sweep, "_sweep_qr", observed),
        patch.object(sweep.la, "qr", checked),
    ):
        q, r = sweep._support_qr(value, 2e-15 * max(n, 1e-300), 32, ev, lambda: None)
    assert len(invoked) == 1 and digest(value) == refdigest
    assert ev.get("support_rows_skipped", 0) == (
        rows - len(true) if 0 < len(true) < rows else 0
    )
    assert q is not None and q.shape == (rows, len(r))
    assert not np.any(q[~np.any(value != 0, axis=1)])
    rel = np.linalg.norm(value - q @ r) / max(n, 1e-300)
    orth = np.linalg.norm(q.conj().T @ q - np.eye(q.shape[1]))
    assert rel <= 1e-14 and orth <= 1e-13
    if flaw == "hidden":
        assert len(qr_inputs) == 2 and not ev.get("sampled_basis_accepts")
    evidence(
        "gather",
        shape=value.shape,
        layout=order,
        special=flaw,
        nonzero_rows=len(true),
        qr_inputs=qr_inputs,
        rank=len(r),
        relative=rel,
        orthogonality=orth,
        sha=refdigest,
        event=ev,
    )


class Model:
    """Complex diagonal with a nonconstant phase. Out-of-sample errors are independently checked."""

    support_qr = True
    diagnostics = None

    def __init__(self, n):
        self.a = self
        self.d = np.linspace(0.82, 1.04, n) + 1j * np.linspace(0.04, 0.35, n)
        self.event = dict(
            max_backward_error=0.0,
            max_relative_residual=0.0,
            max_sampled_backward_error=0.0,
        )
        self.assembly_generation = 1
        self.tolerance = 1e-12
        self.calls = []
        self.change = None
        self.hit = None
        self.checks = []

    def __len__(self):
        return len(self.d)

    def __matmul__(self, x):
        return self.d[:, None] * x

    def checkpoint(self):
        pass

    def solve(self, b):
        self.calls.append(b.shape[1])
        if self.change is not None:
            if self.change == "generation":
                self.assembly_generation += 1
            else:
                self.tolerance *= 0.5
            # Alter only unused rows. A zero residual alone cannot detect a version change.
            self.d[-8:] *= 1.01
            self.change = None
        return b / self.d[:, None]

    def reconstruction_errors(self, x, b, residual):
        v = scaled(self, x, b)
        self.checks.append(float(v.max()))
        if self.hit is not None:
            v[17] = self.hit
            self.hit = None
        return v, v.copy()


def scaled(f, x, b):
    e = abs(f @ x - b).sum(axis=0)
    den = np.max(abs(f.d)) * abs(x).sum(axis=0) + abs(b).sum(axis=0)
    return np.divide(e, den, out=np.zeros_like(e), where=den != 0)


def solve(f, b, state):
    stamp = digest(b)
    x = sweep.solve(f, b, basis_state=state, setting="on")
    assert digest(b) == stamp and np.isfinite(x).all()
    err = scaled(f, x, b)
    assert max(err) <= LIMIT
    assert np.all(x[:, np.all(b == 0, axis=0)] == 0)
    return x


def excitation(idx, power=0, rank=2):
    v = np.zeros((791, 80), complex)
    v[idx] = (
        10.0**power
        * (rng.normal(size=(len(idx), rank)) + 1j * rng.normal(size=(len(idx), rank)))
        @ rng.normal(size=(rank, 80))
    )
    v[:, 4] = 0
    return v


for layout in ("C", "F", "strides"):
    for dims in (
        (321, 0, 127),
        (789, 1, 192),
        (257, 13, 256),
        (301, 47, 361),
        (512, 512, 105),
        (1023, 299, 128),
        (1024, 1000, 256),
        (2301, 111, 256),
    ):
        arguments(*dims, layout, "normal")
    for variant in ("tiny", "minimum", "hidden", "signed"):
        arguments(805, 37, 256, layout, variant)


groups = [np.arange(i, 750, 4) for i in range(4)]
v = [excitation(g, -200 if i == 2 else 0) for i, g in enumerate(groups)]
f = Model(791)
s = sweep.SweepBasis(40)
for i in (0, 1, 2, 3, 2, 0):
    x = solve(f, v[i], s)
    if i == 2:
        assert abs(x[groups[i]]).max() > 0 and abs(x[groups[i]]).max() < 1e-195
    assert s.q is not None and not np.any(s.q[s.inactive])
ev = f.event["sweep_compression"]
assert ev["support_extensions"] == 3 and ev["reused_basis_batches"] >= 4
evidence("changing_support", event=ev, calls=f.calls, verified=f.checks)

f = Model(791)
s = sweep.SweepBasis(7)
for g in groups:
    solve(f, excitation(g, rank=5), s)
ev = f.event["sweep_compression"]
assert ev["basis_restarts"] == 3 and not ev["fallback_batches"]
evidence("restart", calls=f.calls, event=ev)

for reason in ("generation", "tolerance", "over", "nonfinite", "boundary"):
    f = Model(791)
    s = sweep.SweepBasis(64)
    solve(f, v[0], s)
    if reason in ("generation", "tolerance"):
        f.change = reason
    else:
        f.hit = {
            "over": np.nextafter(LIMIT, np.inf),
            "nonfinite": np.nan,
            "boundary": LIMIT,
        }[reason]
    x = solve(f, v[0] + v[1], s)
    ev = f.event["sweep_compression"]
    if reason == "boundary":
        assert not ev["fallback_batches"]
    else:
        assert (
            f.calls[-1] == 80
            and ev["fallback_columns"] == 80
            and s.x is s.scale is s.q is None
        )
        assert np.array_equal(x, (v[0] + v[1]) / f.d[:, None])
        solve(f, v[1], s)
        assert s.operator_version == sweep._operator_version(f)
    evidence("guard_" + reason, event=ev, calls=f.calls, independent=f.checks)

for power in (-290, -310):
    f = Model(791)
    s = sweep.SweepBasis(64)
    solve(f, v[0], s)
    tiny = excitation(groups[2], power)
    with warnings.catch_warnings(record=True) as warns:
        warnings.simplefilter("always")
        x = solve(f, tiny, s)
    assert abs(x).max() > 0
    evidence(
        "small_rhs",
        power=power,
        active=int(np.any(tiny != 0, axis=1).sum()),
        peak=float(abs(x).max()),
        calls=f.calls,
        warnings=[w.category.__name__ for w in warns],
        event=f.event["sweep_compression"],
    )


class Deny:
    def __init__(self, at):
        self.at = at
        self.record = []

    def require_additional(self, size, label):
        self.record.append((size, label))
        if len(self.record) == self.at:
            raise MemoryError("intentional admission refusal")


for stop in (1, 2):
    f = Model(791)
    s = sweep.SweepBasis(64)
    solve(f, v[0], s)
    first = s.q
    before = digest(s.q)
    ledger = Deny(stop)
    with patch.object(memory_budget, "current", return_value=ledger):
        value = solve(f, v[1], s)
    assert np.array_equal(value, v[1] / f.d[:, None])
    ev = f.event["sweep_compression"]
    assert first is s.q and digest(s.q) == before and f.calls[-1] == 80
    assert ev["qr_memory_refusals"] == 1 and ev.get("basis_restarts", 0) == 0
    assert len(ledger.record) == stop
    assert ledger.record[0][0] == len(groups[1]) * 80 * 16 + 791 * (
        np.dtype(np.intp).itemsize + 4
    )
    solve(f, v[1], s)
    assert s.q.shape[1] > first.shape[1]
    evidence("refusal", at=stop, reserved=ledger.record, event=ev, calls=f.calls)

for exc in (MemoryError, InterruptedError, KeyboardInterrupt):
    f = Model(791)
    s = sweep.SweepBasis(64)
    solve(f, v[0], s)
    calls = list(f.calls)
    before = digest(s.q)
    try:
        with patch.object(sweep, "_sweep_qr", side_effect=exc("diagnostic")):
            solve(f, v[1], s)
    except exc as e:
        assert str(e) == "diagnostic"
    else:
        raise AssertionError("hard failure did not propagate")
    assert f.calls == calls and digest(s.q) == before
    solve(f, v[1], s)
    evidence("error", kind=exc.__name__, retried_explicitly=True, calls=f.calls)


for stop in (1, 2, 3):
    points = []

    def cancel():
        points.append(1)
        if len(points) == stop:
            raise InterruptedError("checkpoint")

    try:
        sweep._support_qr(np.tile(v[0], (1, 4)), 1e-12, 48, {}, cancel)
    except InterruptedError:
        assert len(points) == stop
    else:
        raise AssertionError("cancel missed")
    evidence("checkpoint", number=stop)

dump(out / "result.json", results)
print(len(results), "independent QR checks passed")
