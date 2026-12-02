"""Change only the electrical scale of a public PEC polygon and compare both solvers."""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import psutil


def fixture(source, destination, frequency, ppw):
    lines = source.read_text().splitlines()
    panels = 0
    segments = []
    for i, line in enumerate(lines):
        if line.startswith('properties:'):
            panels += int(line.split()[2])
            segments.append((i+1, np.asarray([float(x) for x in lines[i+1].split()])))
    perimeter = sum(np.linalg.norm(x[2:] - x[:2]) for _, x in segments)
    scale = (299792458.0 / (frequency * 1e9)) * panels / (ppw * perimeter)
    for i, points in segments:
        lines[i] = ' '.join(format(v, '.17g') for v in points * scale)
    destination.write_text('\n'.join(lines) + '\n')
    return dict(panels=panels, perimeter_m=scale*perimeter, wavelength_m=299792458.0/(frequency*1e9),
                mean_ppw=ppw, scale=scale)


def run(args):
    args.out.mkdir(parents=True, exist_ok=True)
    geo = args.out/'pentagon.geo'
    subprocess.run([sys.executable, str(args.study/'geos.py'), 'dense', str(args.size), str(geo)], check=True)
    geom = fixture(geo, geo, args.ghz, args.ppw)
    record = dict(geometry=geom, frequency_ghz=args.ghz, budget=args.cpus,
                  host=platform.platform(), logical=os.cpu_count(), physical=psutil.cpu_count(logical=False),
                  memory_bytes=psutil.virtual_memory().total, runs=[])
    print('HOST', json.dumps({k:v for k,v in record.items() if k != 'runs'}), flush=True)
    reference = None
    for index, mode in enumerate(('dense','compressed','compressed','dense')):
        prefix = args.out/f'{index}-{mode}'
        cmd = [sys.executable, str(args.study/'prof.py'), '--root', str(args.root.resolve()),
               '--geo', str(geo), '--freq', str(args.ghz), '--angles','180', '--cpus',str(args.cpus),
               '--noprofile','--factorization',mode,'--out',str(prefix)]
        row = dict(index=index, requested=mode)
        start = time.monotonic()
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=480)
            row.update(exit_code=proc.returncode)
            if proc.returncode:
                row.update(status='failed', reason=proc.stderr.splitlines()[-1:] or proc.stdout.splitlines()[-1:])
            else:
                diagnostics = json.loads(prefix.with_suffix('.meta.json').read_text())
                timer = json.loads(prefix.with_suffix('.json').read_text())
                meta = diagnostics
                factors = meta.get('compressed_factors',{})
                row.update(status='completed', solve_s=timer['wall'], peak_rss_mib=timer['peak_rss_mib'],
                           gate=meta['quality_gate']['passed'], residual=meta['residual_norm_max'],
                           condition=meta['condition_est_max'],assembly_threads=meta['execution_threads']['assembly'],
                           blas_threads=sorted({p['num_threads'] for a in meta.get('linear_algebra_execution',[])
                                                for p in a.get('pools',[]) if 'num_threads' in p}),
                           actual=meta.get('linear_backend'), hmatrix_s=meta['runtime_profile']['stage_seconds'].get('hmatrix_operator_assembly'),
                           factor_modes={k:sorted({str(x.get('method',x.get('kind',''))) for x in vs}) for k,vs in factors.items()} if isinstance(factors,dict) else {})
                with np.load(prefix.with_suffix('.npz')) as values:
                    fields = {k:values[k] for k in ('TE','TM')}
                assert all(x.shape==(180,) and np.isfinite(x).all() for x in fields.values())
                if mode=='dense' and reference is None:
                    reference=fields
                if reference is not None:
                    row['error']={k:float(np.max(abs(x-reference[k]))/np.max(abs(reference[k]))) for k,x in fields.items()}
        except subprocess.TimeoutExpired:
            row.update(status='timed_out',cap_s=480)
        row['elapsed_s']=time.monotonic()-start
        record['runs'].append(row)
        print('CASE', json.dumps(row), flush=True)
        (args.out/'summary.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','study','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--size',type=int,required=True)
    p.add_argument('--ppw',type=int,required=True)
    p.add_argument('--ghz',type=float,default=12.)
    p.add_argument('--cpus',type=int,default=4)
    run(p.parse_args())
