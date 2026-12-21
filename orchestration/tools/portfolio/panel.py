"""Local, explicit start only. Never interpret remote tasks, commands, or settings."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from shapes import CASES

HERE = Path(__file__).resolve().parent
ROUNDS = 3


def invoke(root, key, arm, mode, folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('GHOST_', 'PYTHONPATH'))}
    env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', GHOST_2D_MIRROR_LU='0')
    output = subprocess.check_output([sys.executable, '-B', str(HERE/'measure.py'), str(root),
                                      key, arm, mode, str(folder)], env=env, text=True)
    return json.loads(output)


def errors(x, ref):
    peak = abs(ref).max(axis=0)
    if np.any(peak <= 0) or x.shape != ref.shape or ref.shape != (361, 2):
        raise ValueError('invalid reference')
    mask = abs(ref) >= 1e-4 * peak
    ratio = x[mask]/ref[mask]
    error = abs(x-ref)/peak
    return dict(field=error.max(axis=0).tolist(), misses=int((error > 1e-10).sum()),
                db=float(abs(20*np.log10(abs(ratio))).max()),
                phase=float(abs(np.angle(ratio, deg=True)).max()), low=int((~mask).sum()),
                null=float(error[~mask].max(initial=0.)))


def audit(base, trial, key):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        data = {}
        for root, arm in ((base, 'base'), (trial, 'trial'), (base, 'ref')):
            data[arm] = invoke(root, key, arm, 'audit', tmp)
        ref = np.load(path/'ref.npy', allow_pickle=False)
        for arm in ('base', 'trial'):
            data[arm]['accuracy'] = errors(np.load(path/(arm+'.npy'), allow_pickle=False), ref)
        return data


def plan():
    for r in range(ROUNDS):
        for i in range(len(CASES)):
            k = (i + 5*r) % len(CASES)
            order = ('base', 'trial') if (k+r) % 2 == 0 else ('trial', 'base')
            yield r, CASES[k], order


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('base', type=Path)
    parser.add_argument('trial', type=Path)
    parser.add_argument('mode', choices=('audit', 'time'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if not sys.platform.startswith('linux') or args.base.samefile(args.trial):
        raise ValueError('need separate local Linux trees')
    roots = dict(base=args.base.resolve(), trial=args.trial.resolve())
    with args.output.open('xb') as file:
        def save(row):
            line = json.dumps(row, allow_nan=False, separators=(',', ':'))+'\n'
            file.write(gzip.compress(line.encode(), mtime=0))
            file.flush()
        if args.mode == 'audit':
            for key in CASES:
                rows = audit(**roots, key=key)
                save(rows)
                print(key, rows['trial']['calls'], rows['trial']['accuracy']['field'], flush=True)
        else:
            for r, key, order in plan():
                for arm in order:
                    row = invoke(roots[arm], key, arm, 'time', '-')
                    save(dict(row, repeat=r))
                    print(r, key, arm, row['n'], round(row['wall'], 3), flush=True)


if __name__ == '__main__':
    main()
