"""Diagnostic only. Measure 8 extra rows on a single leaf. Never return a field."""
import json, sys, time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from ghost_backend.compressed import hmatrix as hm
from screen import request, EndScreen

CASES = dict(
    offset="280,12,grain,1,777,1,1,auto",
    magnetic="288,8,dual,1,1024,1,1,auto",
    lossy="160,14,lossy,1,512,2,1,auto",
    oval="304,18,oval,0.8,1777,1,1,auto",
    petal="272,24,petal,1.2,1277,1,1,auto")
sample = hm._sample


def errors(op, rows, values, tail):
    # Same normalization as the initial _validate, including the calibration scale.
    approx = op._get_positions(rows, np.arange(op.n))
    err = abs(approx-values)
    physical = (err.sum(axis=1) + tail)/op.operator_norm
    err *= op.compression_columns[None, :]
    scaled = ((err.sum(axis=1) + tail*op.compression_columns.max())
              * op.compression_rows[rows] / op.compression_norm)
    assert np.isfinite(physical+scaled).all()
    return np.column_stack((physical, scaled))


def monitor(oracle, targets, count, *, validation=False):
    if not validation:
        return sample(oracle, targets, count)
    started = time.perf_counter()
    op = targets[0]
    ids = op.sample_rows.copy()
    assert len(targets)==2
    for t in targets:
        t.verify_integrity("inspect calibration")
        assert np.array_equal(ids, t.sample_rows) and np.array_equal(op.order,t.order)
    # Oracle inputs from calibration, before the first holdout is drawn.
    values = []
    for t in targets:
        step = max(1, hm.VALIDATION_CHUNK_BYTES // (16*t.n))
        e = np.vstack([errors(t,ids[k:k+step], t.sample_values[k:k+step],
                              t.sample_tail[k:k+step]) for k in range(0,len(ids),step)])
        assert np.allclose(e.max(axis=0), [t.calibration_error,
                           t.scaled_calibration_error], rtol=1.e-7, atol=1.e-19)
        values.append(e)
    scores = np.stack(values).max(axis=(0,2))
    index = int(scores.argmax())
    winner = int(ids[index])
    tree = op.tree
    mask = (tree.left < 0) & (tree.start <= winner) & (tree.stop > winner)
    leaf, = np.flatnonzero(mask)
    a,b = int(tree.start[leaf]),int(tree.stop[leaf])
    # No oracle values outside calibration or previously observed failure ids
    # are used to choose the leaf. Do not average both channels.
    record.update(n=op.n, calibrated=ids.tolist(), worst_position=winner,
                  top=float(scores[index]), leaf=[a,b], leaves=int(sum(tree.left<0)),
                  rank_seconds=time.perf_counter()-started)
    with patch.object(hm, 'secrets', SimpleNamespace(randbits=lambda n:777)):
        sample(oracle, targets, count, validation=True)
    for t in targets:
        assert np.array_equal(op.sample_rows,t.sample_rows)
        t._validate() # This test is only for a passing control.
    rng = np.random.default_rng(34001)
    pool = np.setdiff1d(np.arange(a,b), np.r_[ids,op.sample_rows])
    parts = np.array_split(pool,8)
    assert min(map(len, parts)) > 0
    selected = np.array([rng.choice(x) for x in parts], dtype=np.int64)
    start = time.perf_counter()
    fetch = hm._Fetcher(oracle,op.order,op.checkpoint,tail_rows=selected)
    ref = fetch(selected,np.arange(op.n))
    assert fetch.entries==8*op.n
    results = {t.oracle.pol:errors(t,selected,x,y).tolist()
               for t,x,y in zip(targets,ref,fetch.tails)}
    assert len(results)==2
    record.update(probe_seconds=time.perf_counter()-start, extra=fetch.entries,
                  errors=results, rows=selected.tolist(), holdout=op.sample_rows.tolist(),
                  trigger=bool(np.max(list(results.values()))>hm.OPERATOR_ERROR_LIMIT))
    for t in targets:
        t.verify_integrity("after diagnostics")
    raise EndScreen


if __name__=='__main__':
    key, dest = sys.argv[1:]
    record = dict(case=key)
    try:
        with patch.object(hm,'_sample',monitor):
            if key=='air':
                request(8,4)
            else:
                import sample as driver
                driver.install=lambda *args: []
                driver.run(CASES[key],'stock','screen',key,'.','34')
    except EndScreen:
        assert 'trigger' in record
        Path(dest).write_text(json.dumps(record,indent=1,allow_nan=False)+'\n')
        print(key,record['top'],record['leaf'],record['trigger'],flush=True)
    else:
        raise AssertionError('No sample reached')
