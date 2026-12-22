"""Boundary eligibility and partial multi-block reload checks for the isolated prototype."""
import hashlib
import json
from unittest.mock import patch
import numpy as np
from security import block, Dummy, expect, s, OperatorIntegrityError


def digest(x):
    return hashlib.sha256(x).digest()


def test_limit(entries):
    rng = np.random.default_rng(67017)
    a = np.empty((1, entries), np.complex128)
    a.view('u8')[:] = rng.bit_generator.random_raw(a.view('u8').shape)
    a.flags.writeable = False
    b = a.copy()
    b.view('u8')[:, ::9] ^= 1
    b.flags.writeable = False
    before = digest(a), digest(b)
    cold = s.pack(a, b)
    assert (cold is not None) == (s.MINIMUM <= a.nbytes <= s.CAP)
    if cold is not None:
        assert digest(cold.unpack()) == before[1]
        assert 0 < cold.packed <= .8 * b.nbytes
    assert (digest(a), digest(b)) == before


def test_cut(cut, exception, damage=False):
    rows, expected = [], []
    for i in range(5):
        a = np.full((128, 129), i+3j, dtype=np.complex128)
        b = a.copy()
        b[0, i] = -2+1j
        expected.append(digest(b))
        right = block(b)
        s.try_store(block(a), right)
        rows.append(right)
    calls = []

    def admit(size):
        if len(calls) == cut:
            raise exception()
        calls.append(size)

    def verify(stage):
        for row in rows:
            if row._checksum() != row.checksum:
                raise OperatorIntegrityError('payload differs')

    state = Dummy(_cold=True, near=rows, checkpoint=lambda: None, verify_integrity=verify)
    with patch.object(s, 'admit', side_effect=admit):
        expect(exception, lambda: s.restore(state))
    assert state._cold and len(calls) == cut
    assert all(isinstance(row.u, s.Patch) == (i >= cut) for i, row in enumerate(rows))
    if damage:
        rows[0].u[1, 1] += 1
    with patch.object(s, 'admit', return_value=None):
        if damage:
            expect(OperatorIntegrityError, lambda: s.restore(state))
            assert state._cold
        else:
            s.restore(state)
            assert not state._cold and [digest(row.u) for row in rows] == expected


if __name__ == '__main__':
    for n in (s.MINIMUM//16, s.CAP//16):
        for offset in (-1, 0, 1):
            test_limit(n+offset)
    for exc in (MemoryError, KeyboardInterrupt):
        for cut in range(5):
            test_cut(cut, exc)
            if cut:
                test_cut(cut, exc, damage=True)
    print(json.dumps(dict(min_max_edges=6, partial_retries=10, previous_block_damage=8)))
