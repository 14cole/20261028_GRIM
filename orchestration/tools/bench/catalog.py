"""Fixed, reviewed GHOST 2D benchmarks. The ledger cannot add programs or arguments."""
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = 'G2D-0006'
ASSIGNMENT = 'de1627d1942854d38a66fe0f63d257055a8f810869efd6cc31e861ada2ec4091'
BASE = '9031e3af37857db4cd78c330b57722d0f03885a4'
HEAD = '8c343ea738e8a641ecd64e946611808c2e3b58e6'
TREES = {BASE: 'dd7d372d3ad4619c20c3316508ff661fc354b56c',
         HEAD: '6bb8d9628802c1c5a19d7f43d8182fc0013b3452'}
# Name, GHz, RAM ceiling in GiB, per-segment sizing. Same inputs as the #79 driver.
CASES = {
    'trap': ('trap2', [8, 11, 16, 24, 34, 46], 3.28, None),
    'pair': ('rotated80', [6, 9, 14, 18, 25, 32], 3.3, -20),
    'foil': ('airfoil', [.7, 1.05, 1.4, 1.75, 2.1, 2.45], 4.5, None),
    'blob': ('blob3', [1.2, 1.8, 2.4, 3, 4.6, 6.6], 3.45, None),
    'trap-tail': ('trap2', [8, 11, 16, 46], 3.2, None),
    'pair-tail': ('rotated80', [6, 8, 11, 32], 3.27, -20),
    'blob-tail': ('blob3', [1.2, 1.8, 2.4, 6.6], 3.42, None),
    'foil-tail': ('airfoil', [.7, 1.05, 2.45], 4.3, None),
    'control': ('rotated80', [.7, 1., 1.25, 1.45, 1.65], 3.2, 94),
    'pair32': ('rotated80', [32], 3.3, -20),
    'smoke': ('rotated80', [1., .82], 1., 14),
    'spawn': ('rotated80', [1., .82], 2.5, 18),
    'compressed': ('rotated80', [1., 1.12], 2., 80),
}
TRIAL = {'smoke', 'spawn', 'compressed'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for buf in iter(lambda: f.read(1 << 20), b''):
            h.update(buf)
    return h.hexdigest()


def export(repo, revision, dest):
    """Export raw blobs. No checkout, filters, Git hooks, moving refs or untracked files."""
    tree = TREES[revision]

    def git(*args, data=None):
        return subprocess.check_output(['git', '--no-lazy-fetch', '--no-replace-objects', '-C', str(repo), *args],
                                       input=data)
    root = git('rev-parse', revision + ':tools/GHOST').decode().strip()
    require(root == tree, 'GHOST source tree differs from the reviewed tree')
    entries = []
    for line in git('ls-tree', '-rz', tree).split(b'\0'):
        if not line:
            continue
        meta, name = line.decode().split('\t', 1)
        mode, kind, sha = meta.split()
        require(mode in ('100644', '100755') and kind == 'blob'
                and '\\' not in name and ':' not in name and not name.startswith('/')
                and '..' not in name.split('/'), 'unsafe tree entry')
        entries.append((sha, name))
    raw = git('cat-file', '--batch', data=''.join(s+'\n' for s, _ in entries).encode())
    i = 0
    dest.mkdir()
    for sha, name in entries:
        j = raw.index(b'\n', i)
        oid, kind, length = raw[i:j].split()
        content = raw[j+1:j+1+int(length)]
        i = j + 2 + int(length)
        require(oid.decode() == sha and kind == b'blob'
                and hashlib.sha1(b'blob '+length+b'\0'+content).hexdigest() == sha,
                'incorrect Git blob')
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(content)
    require(i == len(raw), 'incomplete export')


def settings(case, threads, workers, budget):
    name, freqs, cap, size = CASES[case]
    if budget is not None:
        require(case not in TRIAL and .5 <= budget <= 8, 'unsupported memory budget')
        cap = budget
    return dict(case=case, name=name, frequencies=freqs, cap=cap, size=size,
                mesh='adaptive' if case == 'control' else 'global', threads=threads,
                workers=2 if case == 'spawn' else workers,
                backend='compressed' if case == 'compressed' else 'automatic',
                ref_cap=cap if case in TRIAL else 6.)


def jobs(config):
    for setting in config['workloads']:
        for arm in ('A', 'B'):
            yield dict(setting, arm=arm, pair=0)
        for i in range(config['pairs']):
            for arm in ('AB' if i % 2 == 0 else 'BA'):
                yield dict(setting, arm=arm, pair=i+1)


def fields(path, job):
    n = len(job['frequencies'])
    require(path.stat().st_size == n*361*2*16, 'wrong field count')
    values = np.fromfile(path, dtype='<c16').reshape(n, 361, 2)
    require(np.isfinite(values).all(), 'nonfinite fields')
    return values


def compare(actual, ref):
    """Peak is per frequency and polarization. Near-null phase is undefined at zero."""
    require(actual.shape == ref.shape and ref.ndim == 3 and ref.shape[-1] == 2,
            'field shape mismatch')
    peak = abs(ref).max(axis=1, keepdims=True)
    require((peak > 0).all() and np.isfinite(peak).all(), 'invalid reference peak')
    level = abs(ref)/peak
    delta = abs(actual-ref)/peak
    visible = level >= 1e-4
    require(np.isfinite(delta).all() and (abs(actual[visible]) > 0).all(), 'invalid field')
    ratio = actual[visible]/ref[visible]
    result = dict(columns=ref.size, field=float(delta.max()),
                  vv=float(delta[:, :, 0].max()), hh=float(delta[:, :, 1].max()),
                  db=float(abs(20*np.log10(abs(ratio))).max()),
                  degrees=float(abs(np.angle(ratio, deg=True)).max()),
                  under60=int((level < 1e-3).sum()), nulls=int((~visible).sum()), below=float(delta[~visible].max(initial=0)),
                  weakest=float(level.min()))
    require(all(math.isfinite(v) for v in result.values()), 'nonfinite comparison')
    return result


def limits(errors, checks):
    require(errors['field'] <= 1e-10, 'field limit exceeded')
    for item in checks:
        require(all(0 <= item[k] <= 1e-12 for k in ('physical', 'equilibrated')),
                'all-row backward error limit exceeded')
    # These are exploratory indicators, never a product gate.
    return errors['db'] <= 1e-5 and errors['degrees'] <= 1e-5 and errors['below'] <= 1e-4*math.sin(math.radians(1e-5))
