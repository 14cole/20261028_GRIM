"""Run Claude's fixed-mesh conductor table at a specified logical CPU budget."""
import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np
import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='product checkout')
    parser.add_argument('study', type=Path, help='exported Claude improvement-study directory')
    parser.add_argument('out', type=Path)
    parser.add_argument('--cores', type=int, required=True)
    parser.add_argument('--min-physical', type=int, default=1, help='required host physical core count')
    parser.add_argument('--reverse', action='store_true', help='reverse each backend pair')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cpus = os.sched_getaffinity(0) if hasattr(os, 'sched_getaffinity') else range(os.cpu_count())
    available = len(cpus)
    siblings = [Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list') for cpu in cpus]
    if siblings and all(path.exists() for path in siblings):
        physical_in_affinity = len({path.read_text().strip() for path in siblings})
    else:
        physical_in_affinity = psutil.cpu_count(logical=False)
    cpu_max = Path('/sys/fs/cgroup/cpu.max')
    quota = cpu_max.read_text().strip() if cpu_max.exists() else ''
    if quota and quota.split()[0] != 'max':
        amount, period = map(int, quota.split())
        available = min(available, amount // period)
    if args.cores > available:
        raise SystemExit(f'Requested {args.cores} CPUs but only {available} are available')
    host = dict(os=platform.platform(), logical=os.cpu_count(), physical=psutil.cpu_count(logical=False),
                cpu_max=quota, available_logical=available, memory_bytes=psutil.virtual_memory().total,
                physical_in_affinity=physical_in_affinity, budget=args.cores)
    if physical_in_affinity is None or min(physical_in_affinity, available) < args.min_physical:
        raise SystemExit(f'Insufficient physical CPU capacity in this allocation for {args.min_physical} cores')
    print(json.dumps(host), flush=True)
    rows = []
    for size in (3000, 6000, 10000):
        records, fields = {}, {}
        order = ('compressed', 'dense') if size == 6000 else ('dense', 'compressed')
        if args.reverse:
            order = order[::-1]
        for mode in order:
            prefix = args.out / f'{size}-{mode}'
            command = [sys.executable, str(args.study / 'prof.py'), '--root', str(args.root.resolve()),
                       '--geo', str(args.study / 'results' / f'dense{size}.geo'), '--freq', '2',
                       '--factorization', mode, '--cpus', str(args.cores), '--angles', '180',
                       '--noprofile', '--out', str(prefix)]
            subprocess.run(command, check=True)
            data = json.loads(prefix.with_suffix('.json').read_text())
            meta = json.loads(prefix.with_suffix('.meta.json').read_text())
            actual_blas = sorted({pool['num_threads'] for stage in meta.get('linear_algebra_execution', [])
                                  for pool in stage.get('pools', []) if 'num_threads' in pool})
            if not meta['quality_gate']['passed']:
                raise RuntimeError(f'Quality gate refused {mode} at {size}')
            records[mode] = dict(seconds=data['wall'], process_peak_mib=data['peak_rss_mib'],
                                 assembly_threads=meta['execution_threads']['assembly'],
                                 blas_threads_seen=actual_blas, residual=meta['residual_norm_max'])
            with np.load(prefix.with_suffix('.npz')) as sample:
                fields[mode] = {k: sample[k] for k in ('TE', 'TM')}
            if any(a.shape != (180,) or not np.isfinite(a).all() for a in fields[mode].values()):
                raise ValueError(f'Incomplete field from {mode} at {size}')
        errors = {k: float(np.max(np.abs(v - fields['compressed'][k])) / np.max(np.abs(v)))
                  for k, v in fields['dense'].items()}
        rows.append(dict(requested_panels=size, timings=records, relative_field_error=errors))
        print(json.dumps(rows[-1]), flush=True)
        (args.out / 'ladder.json').write_text(json.dumps(dict(host=host, cases=rows), indent=2) + '\n')


if __name__ == '__main__':
    main()
