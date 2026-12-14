"""Run one asymmetric paired-sheet measurement in a fresh process.

Examples from tools/GHOST
  python scripts/benchmark_twod_sheet_scale.py separate --out separate.json
  python scripts/benchmark_twod_sheet_scale.py disk --out disk.json
  python scripts/benchmark_twod_sheet_scale.py compare separate.json disk.json
"""
import argparse
import errno
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import warnings

import numpy as np
import psutil

import benchmark_twod_asymmetric as bench
from ghost_backend.compressed import sheet_spool
from ghost_backend.twod.assembly.native import far


def scene(count):
    """Two rotated dielectrics with an attached bow and a free tapered card.

    Geometry from the independent PR 54/55 review (mkscene.py, audit c782cf5).
    """
    def blob(n):
        t = np.pi - 2*np.pi*np.arange(n)/n
        x = np.cos(t) + .65*np.cos(2*t) - .65 + .12*np.sin(3*t + .9)
        y = 1.5*np.sin(t) + .30*x + .15*np.cos(3*t + .4)
        return np.column_stack((x, y))

    def edges(points, loop=True):
        pairs = zip(points, np.roll(points, -1, axis=0) if loop else points[1:])
        return ['%.14g %.14g %.14g %.14g' % (*p, *q) for p, q in pairs]

    a = .05*blob(count) + [-.10, 0.]
    theta = np.deg2rad(40.)
    c, s = np.cos(theta), np.sin(theta)
    b = (.035*blob(count-count//7)) @ np.array([[c, s], [-s, c]]) + [.13, .02]
    left, right = a[np.argmax(a[:, 0])], b[np.argmin(b[:, 0])]
    mid = .5*(left+right) + [0., .03]
    panels = count//12
    t = np.linspace(0, 1, panels+1)[:, None]
    bow = (1-t)**2*left + 2*t*(1-t)*mid + t**2*right
    lines = ['Title: Sheet assembly scale test', 'Segment: A 3', 'properties: 3 1 0 1 0',
             *edges(a), '', 'Segment: B 3', 'properties: 3 1 0 2 0', *edges(b), '',
             'Segment: card 1', 'properties: 1 1 10 0 0', *edges(bow, False), '',
             'Segment: free 1', f'properties: 1 {panels} 11 0 0', '-.06 -.11 .10 -.085', '',
             'IBCS_Resistances:', '10 constant 120 -35 0 0', '11 linear 40 -10 500 80', '',
             'Dielectrics:', '1 3.4 -0.08 1 0', '2 2.2 -0.18 1.1 -0.015', '']
    return bench.build_geometry_snapshot(*bench.parse_geometry('\n'.join(lines)))


def measure(mode, threads, small):
    if far.library() is None:
        raise RuntimeError('Native far library required')
    count, frequency = (770, 8.8) if small else (7770, 88.)
    snapshot = scene(count)
    spool = sheet_spool.SheetSpool
    finish, write = spool.finish, sheet_spool._StoredBlock.__init__
    files = []
    sizes = []
    injected = []
    written = 0

    def record(pair, operator):
        finish(pair, operator)
        sizes.append(pair.size)
        if mode == 'corrupt':
            # Damage one byte in the private file after validation, before reload.
            pair.file.seek(-1, 2)
            value = pair.file.read(1)[0]
            pair.file.seek(-1, 2)
            pair.file.write(bytes([value ^ 1]))
            pair.file.flush()
            injected.append('checksum')

    def store(block, file, lock, value):
        nonlocal written
        if not files:
            files.append(file)
        if mode == 'full' and written >= 8*1024**2:
            injected.append('ENOSPC')
            raise OSError(errno.ENOSPC, 'Injected scratch write failure')
        write(block, file, lock, value)
        written += block.nbytes

    pairing = 'separate' if mode == 'separate' else 'disk'
    env = dict(GHOST_HMATRIX_SHEET_PAIR=pairing, GHOST_HMATRIX_EXPERIMENT='standard')
    with tempfile.TemporaryDirectory() as directory:
        with (patch.dict(os.environ, env),
              patch.object(bench, 'geometry', return_value=(snapshot, directory, frequency, 'meters')),
              patch.object(sheet_spool, 'temporary_directory', return_value=directory),
              patch.object(spool, 'finish', record),
              patch.object(sheet_spool._StoredBlock, '__init__', store),
              warnings.catch_warnings(record=True) as caught):
            warnings.simplefilter('always')
            report, fields = bench.run('sheet-scale', 'compressed', threads)
        if any(not f.closed for f in files) or list(Path(directory).iterdir()):
            raise RuntimeError('Scratch file leaked')
    if sys.platform == 'win32':
        report['peak_mib'] = psutil.Process().memory_info().peak_wset / 1024**2
    targets = [item['shared_query_targets'] for item in report['sampling']]
    messages = [str(item.message) for item in caught]
    print('mode', mode, 'targets', targets, 'injected', injected, 'warnings', messages, flush=True)
    expected = dict(separate=[1, 1], disk=[2, 2], corrupt=[2, 1], full=[1, 1])
    if targets != expected[mode] or bool(sizes) != (mode in ('disk', 'corrupt')):
        raise RuntimeError('Unexpected assembly path')
    if mode in ('corrupt', 'full'):
        reason = 'checksum mismatch' if mode == 'corrupt' else 'Injected scratch write failure'
        if not injected or not any('Rebuilding' in s and reason in s for s in messages):
            raise RuntimeError('Expected scratch failure was not recovered')
    if not small and report['dofs'] < 30000:
        raise RuntimeError('Scale test requires at least 30,000 unknowns')
    if not np.isfinite(fields).all() or report['sampled_backward_error'] > 1e-12:
        raise RuntimeError('Numerical check failed')
    report.update(mode=mode, written_bytes=written, scratch_bytes=sum(sizes),
                  warnings=messages, injected=injected)
    print(json.dumps(report, allow_nan=False))
    report['fields'] = np.column_stack((fields.real, fields.imag)).tolist()
    return report


def compare(paths):
    reports = [json.loads(p.read_text()) for p in paths]
    reference = next(r for r in reports if r['mode'] == 'separate')
    def fields(report):
        real, imag = np.array(report['fields']).T
        return real + 1j*imag
    for report in reports:
        if any(report[key] != reference[key] for key in ('dofs', 'frequency_ghz', 'threads')):
            raise ValueError('Unmatched runs')
        diff = bench.compare(fields(report), fields(reference))
        print(report['mode'], report['dofs'], report['seconds'], report['peak_mib'], diff)
        if not all(e <= 1e-10 for e in diff.values()):
            raise RuntimeError('Field comparison failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('separate', 'disk', 'full', 'corrupt', 'compare'))
    parser.add_argument('paths', nargs='*', type=Path)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--small', action='store_true')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.mode == 'compare':
        if len(args.paths) < 2:
            parser.error('Supply a separate run and one or more test runs.')
        compare(args.paths)
    elif args.out:
        result = measure(args.mode, args.threads, args.small)
        args.out.write_text(json.dumps(result, allow_nan=False))
    else:
        parser.error('Supply --out for the run record.')
