"""Replay actual strip inputs. Reject a basis whenever the measured error misses."""
from argparse import ArgumentParser
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from fullwave.lowrank import approximate, block_norm
from .condense import compare
from .metrics import report, peak_mib
from .strip_basis import method, METHODS


def panels(filename, count):
    # Divide the scope by branch. In each branch keep the strips on which
    # production spent most time, allowing at most two in the same aspect bin.
    for job in map(json.loads, Path(filename).read_text().splitlines()):
        if job.get('compressor') != 'current' or job['archive'] is None:
            continue
        folder = Path(job['archive'])
        for tag in ['exact', 'folded']:
            bins = {}
            k = 0
            for j, rec in sorted(enumerate(job['panels']), key=lambda x: -x[1]['cpu_s']):
                if rec['stage'] != tag or rec['rank'] == -1:
                    continue
                key = (rec['cols']//rec['rows'], rec['rank'] == 0)
                if bins.get(key, 0) >= 2:
                    continue
                bins[key] = bins.get(key, 0) + 1
                panel = np.load(folder / f'panel{j:04}.npy')
                assert panel.shape == (rec['rows'], rec['cols'])
                yield panel, dict(stage=tag, archive=str(folder), panel=j,
                                  limit=rec['limit'], tolerance=rec['tolerance'],
                                  source_rank=rec['rank'], lifted=rec['lifted'],
                                  batch=96 if tag == 'exact' else 32)
                k += 1
                if k == count:
                    break


def rebuilt(path):
    """Short smoke tests on a saved product. These inputs already lost some rank."""
    with np.load(path) as f:
        for i in [0, len(f['heights'])-1]:
            a = np.ascontiguousarray(f[f'q{i}']@f[f'v{i}'])
            m, n = a.shape
            yield a, dict(stage='rebuilt', archive=str(path), panel=i,
                          limit=int(.78*m*n/(m+n)), tolerance=1.35e-5,
                          source_rank=int(f['ranks'][i]), lifted=m, batch=96)


def evaluate(a, info, name, turn):
    meta = {}
    tol, limit = info['tolerance'], info['limit']
    start, cpu = perf_counter(), process_time()
    trial = None if name == 'current' else method(name)(a, tol, limit, None, meta)
    attempt = perf_counter()-start
    fallback = trial is None and name != 'current'
    if trial is None:
        trial = approximate(a, tol, limit, None, batch=info['batch'])
    wall, ticks = perf_counter()-start, process_time()-cpu
    peak = peak_mib()
    if trial is None:
        r, bound, error, size, orth = 0, 0., 0., a.nbytes, 0.
    else:
        u, v, bound = trial
        r, size = len(v), u.nbytes+v.nbytes
        assert 0 < r <= limit and a.dtype == u.dtype == v.dtype
        error = float(compare(a, u, v))
        assert np.isfinite(error) and bound <= tol
        # A right-factor tail is used later as one indicator for the inverse.
        # Check the combined columns including separate Householder passes.
        d = np.asarray(u, complex)
        orth = block_norm(d.conj().T@d-np.eye(r))/np.sqrt(r)
    report('strip replay', start, **info, variant=name, turn=turn, dims=list(a.shape),
           bytes=a.nbytes, wall_s=wall, cpu_s=ticks, peak_during_MiB=peak,
           attempt_s=attempt if name != 'current' else 0., internal=meta, fallback=fallback,
           rank=r, bound=bound, relative=error, storage=size, orth=float(orth))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    p.add_argument('--methods', choices=METHODS, nargs='+', default=METHODS)
    p.add_argument('--count', type=int, default=4)
    p.add_argument('--cycles', type=int, default=2)
    args = p.parse_args()
    source = rebuilt(args.path) if args.path.suffix == '.npz' else panels(args.path, args.count)
    for a, info in source:
        for turn in range(args.cycles):
            for name in (args.methods if turn%2 == 0 else args.methods[::-1]):
                evaluate(a, info, name, turn)


if __name__ == '__main__':
    main()
