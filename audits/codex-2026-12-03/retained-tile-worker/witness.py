"""Replay one native desktop Compressed worker using a two-frequency plan."""
import argparse
from collections import deque
import hashlib
import json
import math
import multiprocessing
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile

PRODUCT = '6d6ad0ddf33d416d808e7c9b3e58319e139fe9bc'
SOURCE = ('969d6aff8ecb84ecd3b9b616faf88ab5a4f75860:'
          'audits/claude-2026-11-28/thin-layer-review/results/q4/480_ring.geo')
RING_SHA256 = '856010849afe0ce11619515bc2706a57fc2c6e86bd9bfc8bf47a7cb13066b7cf'
FREQUENCIES = [3., 3.06]
ANGLES = list(range(0, 360, 2))
RUN_GIB = 9.
WORKERS = 2
CAP_MESSAGE = re.compile(
    r'Compressed operator exceeded its retained-storage cap: (\d+) bytes required, '
    r'(\d+) bytes allowed \((\d+) unknowns, tile (\d+), (\d+)\)\.')


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def ring(repo):
    source = git(repo, 'show', SOURCE).decode('utf-8')
    for before, after, count in [('properties: 1 5 10 0 0', 'properties: 1 54 10 0 0', 8),
                                 ('50 3.2 -0.02 1 0', '50 3.2 -0.02 1.4 -0.08', 1)]:
        if source.count(before) != count:
            raise ValueError('Unexpected source geometry')
        source = source.replace(before, after)
    if hashlib.sha256(source.encode()).hexdigest() != RING_SHA256:
        raise ValueError('Derived ring differs from the measured geometry')
    return source


class Progress:
    def __init__(self):
        self.messages = deque(maxlen=5)
        self.vv_completed = False

    def put_nowait(self, event):
        self.messages.append(event)
        message = event[-1]
        if 'VV:' in message and 'solved 180 of 180 angles' in message:
            self.vv_completed = True


def validate_publication(reply, grant):
    result = reply['result']
    meta = result['metadata']
    if (not meta['quality_gate']['passed'] or meta['panel_count'] != 5184
            or meta['execution_options']['factorization'] != 'compressed'
            or meta['frequency_worker']['cpus'] != 2
            or not math.isclose(meta['frequency_worker']['memory_reservation_gib'], grant)):
        raise RuntimeError('Unexpected quality, mesh, backend or worker allocation')
    peaks = {}
    for name in ('VV', 'HH'):
        rows = result['co_solved_samples'][name]
        if len(rows) != len(ANGLES) or {r['theta_inc_deg'] for r in rows} != set(ANGLES):
            raise RuntimeError(f'Incomplete {name} angle grid')
        amplitudes = [abs(complex(r['rcs_amp_real'], r['rcs_amp_imag'])) for r in rows]
        if not all(r['frequency_ghz'] == FREQUENCIES[0] for r in rows) or not all(map(math.isfinite, amplitudes)):
            raise RuntimeError(f'Invalid {name} frequency or field')
        peaks[name] = max(amplitudes)
    return {'angles_per_channel': len(ANGLES), 'peak_amplitude': peaks, 'quality_gate_passed': True}


def run(repo, revision, temp, progress, record):
    # Export the specified commit, including its bundled native libraries, without changing the checkout.
    sha = git(repo, 'rev-parse', '--verify', '--end-of-options', revision + '^{commit}').decode().strip()
    record['product_commit'] = sha
    archive = temp / 'product.zip'
    git(repo, 'archive', '--format=zip', '--output=' + str(archive), sha, 'tools/GHOST')
    with zipfile.ZipFile(archive) as product:
        product.extractall(temp)
    sys.path.insert(0, str(temp / 'tools/GHOST'))
    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', GHOST_MAX_SOLVE_GB=str(RUN_GIB))

    from ghost_backend.execution import options, frequency_sweep as pool
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
    from ghost_backend.twod.solver import _solve_memory_limit_gb

    settings = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization='compressed',
                                       mesh_strategy='global', mesh_grading=False, basis_order=1))
    args = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(ring(repo))), geometry_units='meters',
                frequencies_ghz=FREQUENCIES, elevations_deg=ANGLES, solver_method='auto', execution_options=settings)
    record.update(geometry_sha256=RING_SHA256, planned_frequencies_ghz=FREQUENCIES, replay_frequency_ghz=3.,
                  pool_width=WORKERS, live_workers=1, run_budget_gib=RUN_GIB)
    with options.cpu_allocation_scope(4), options.execution_scope(settings), preparation_scope(), sweep_mesh_scope(FREQUENCIES):
        cpus = min(options.fresh_cpu_budget(), options.blas_core_budget())
        if cpus != 4 or _solve_memory_limit_gb() < RUN_GIB:
            raise RuntimeError('Replay requires a four-core allowance and a full 9 GiB usable run budget')
        available = RUN_GIB - WORKERS * pool.WORKER_GIB
        records = pool._plan(args, settings, False, FREQUENCIES, WORKERS, available, cpus)
    record['worker_plans'] = [{k: r[k] for k in ('frequency','cpus','memory_gib')} for r in records]
    if len(records) != WORKERS or sum(r['memory_gib'] for r in records) > available:
        record['outcome'] = 'pool_not_admitted'
        return
    chosen, = [r for r in records if r['frequency'] == FREQUENCIES[0]]
    if chosen['cpus'] != 2:
        raise RuntimeError('Replayed worker must have the original two-CPU allocation')
    if sha == PRODUCT and not math.isclose(chosen['memory_gib'], 3.443264365196228, abs_tol=1e-8, rel_tol=0):
        raise RuntimeError('Original commit did not reproduce its planned worker RAM grant')
    pool._initialize(multiprocessing.get_context('spawn').Event(), progress)
    payload = dict(chosen, solver='solve_monostatic_rcs_2d_survey', arguments=args, frequencies=FREQUENCIES,
                   options=settings, precision='double', directory=None, identity=None, certified=False)
    try:
        reply = pool._compute(payload)
    except MemoryError as error:
        match = CAP_MESSAGE.fullmatch(str(error))
        frames = traceback.extract_tb(error.__traceback__)
        if not match or not progress.vv_completed or not any(
                f.name == 'store_tile' and Path(f.filename).parts[-2:] == ('compressed', 'operator.py') for f in frames):
            raise
        required, allowed, unknowns, i, j = map(int, match.groups())
        if unknowns != 10368 or required <= allowed:
            raise
        record.update(outcome='retained_tile_refusal', exception=type(error).__name__, message=str(error),
                      required_bytes=required, allowed_bytes=allowed, tile=[i,j], unknowns=unknowns,
                      matches_original_tile_and_bytes=(required, allowed, i, j)==(1251277840,1251235200,13,93))
    else:
        record.update(outcome='published', **validate_publication(reply, chosen['memory_gib']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd(), help='checkout with both public Git revisions')
    parser.add_argument('--product', default=PRODUCT, help='original pin by default, or a candidate Git revision')
    args = parser.parse_args()
    record = {}
    progress = Progress()
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='ghost-retained-tile-') as directory:
            run(args.repo, args.product, Path(directory), progress, record)
    except Exception as error:
        record.update(outcome='unexpected_error', exception=type(error).__name__, message=str(error))
        traceback.print_exc(file=sys.stderr)
    record.update(elapsed_seconds=time.monotonic()-start, vv_completed=progress.vv_completed,
                  last_progress=list(progress.messages))
    print(json.dumps(record, indent=2), flush=True)
    return 1 if record['outcome']=='unexpected_error' else 0


if __name__ == '__main__':
    sys.exit(main())
