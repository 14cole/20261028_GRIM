"""Independent graded Galerkin reference jobs for Claude's 15 GHz conductor survey."""
import argparse
import json
import os
import resource
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FREQ = 15.
WAVELENGTH = 299792458. / (FREQ * 1.e9)
ANGLES = np.arange(0., 360., 2.)
NOTCH = np.array([[-70., -30.], [80., -35.], [20., 0.], [75., 40.], [-65., 30.]]) / 1000.
TWIN = [
    np.array([[-60., -20.], [-.15, -20.], [-.15, 20.], [-60., 20.]]) / 1000.,
    np.array([[.15, -15.], [50., -15.], [50., 25.], [.15, 25.]]) / 1000.,
]

def discretize(case, ppw, depth, ratio, gap_div, min_length):
    bodies = [NOTCH] if case == 'notch' else TWIN
    lines = [f'Title: {case} 15 GHz independent reference']
    for body_id, body in enumerate(bodies):
        lines += [f'Segment: conductor{body_id}', 'properties: 2 1 0 0 0']
        body = body[::-1]
        for a,b in zip(body, np.roll(body, -1, axis=0)):
            d = b-a
            split = [0., 1.]
            maxlen = WAVELENGTH/ppw
            if case=='twin' and abs(a[0]-b[0])<1e-13 and abs(a[0])<.00016:
                tip = -.015 if body_id == 0 else .020
                split.insert(1, (tip-a[1])/d[1])
                maxlen = min(maxlen, .0003 / gap_div)
            for lo, hi in zip(split[:-1], split[1:]):
                n = max(2, int(np.ceil((hi-lo)*np.linalg.norm(d)/maxlen)))
                s = np.linspace(0.,1.,n+1).tolist()
                for j in range(1,depth+1):
                    f = ratio**j / n
                    if f*(hi-lo)*np.linalg.norm(d) >= min_length:
                        s.extend([f,1.-f])
                pts = [a+d*(lo+(hi-lo)*u) for u in sorted(s)]
                lines.extend(' '.join(f'{x:.17g}' for x in [*p,*q]) for p,q in zip(pts[:-1],pts[1:]))
    return '\n'.join([*lines, 'IBCS_Resistances:', '', 'Dielectrics:', ''])

def main():
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=['notch','twin']);p.add_argument('degree',type=int)
    p.add_argument('ppw',type=float);p.add_argument('depth',type=int)
    p.add_argument('ratio',type=float);p.add_argument('gap_div',type=float)
    p.add_argument('--min-length', type=float, default=6.e-8)
    a=p.parse_args()
    sys.path.insert(0, str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    tag = f'{a.case}-p{a.degree}-h{a.ppw:g}-d{a.depth}-r{a.ratio:g}-g{a.gap_div:g}'
    if a.min_length != 6.e-8:
        tag += f'-floor{a.min_length:g}'
    out = HERE/'results'/tag
    out.mkdir(parents=True, exist_ok=True)
    t=time.monotonic()
    geom=discretize(a.case,a.ppw,a.depth,a.ratio,a.gap_div,a.min_length)
    (out/'input.geo').write_text(geom)
    snap=build_geometry_snapshot(*parse_geometry(geom))
    metadata = vars(a).copy()
    try:
        with cpu_allocation_scope(1):
            r=solve_monostatic_rcs_2d(snap,[FREQ],ANGLES.tolist(),geometry_units='meters',strict_quality_gate=True,
                compute_condition_number=True,
                execution_options=dict(mesh_strategy='global',basis_order=a.degree,factorization='dense',mesh_grading=False,assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=256))
        fields={'angles':ANGLES}
        for pol,channel in [('TE','VV'),('TM','HH')]:
            fields[pol]=np.asarray([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in r['co_solved_samples'][channel]])
        np.savez_compressed(out/'fields.npz',**fields)
        metadata.update({k:r['metadata'].get(k) for k in ['quality_gate','panel_count','dense_largest_system','condition_est_max','polynomial_degree','native_kernel','residual_norm_max']})
    except Exception as exc:
        metadata['refused']=f'{type(exc).__name__}: {exc}'
        (out/'error.txt').write_text(traceback.format_exc())
        raise
    finally:
        if Path('/proc/self/maps').exists():
            libs = (line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines() if '.so' in line)
            metadata['mapped_solver_libraries']=sorted({Path(lib).name for lib in libs if 'GRIM' in lib or 'twod' in lib or 'ghost' in Path(lib).name.lower()})
        metadata.update(elapsed_seconds=time.monotonic()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        (out/'record.json').write_text(json.dumps(metadata,indent=2,default=str)+'\n')
        print(tag, metadata['elapsed_seconds'],metadata.get('panel_count'), metadata.get('condition_est_max'),flush=True)

if __name__=='__main__':
    main()
