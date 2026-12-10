"""Compare a fixed bistatic mesh with an exact circular-cylinder series and same-mesh Dense.

Usage: python orders.py --root <product tree> --out <scratch directory>.
Run with --rescore to score already-generated fields without repeating the solves.
"""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy import special

INC = [67.3, -23., 120., 5., -98., 23.]
OBS = [14., -23., 175., 40., 5., -67., 120., 39., -98., 23., -150., 67.3]
G = 2.8
C0 = 299792458.
CENTER = (0.012, -0.007)
R = 0.038
CORE = 0.021
EPS = 2.65 - 0.14j
MU = 1.1 - 0.025j


def circle_geometry(coated, sides):
    angle = -2*np.pi*np.arange(sides+1)/sides
    radial = np.asarray([np.cos(angle), np.sin(angle)]).T
    radial[-1] = radial[0]
    contours = [('outer', 3, R)]
    if coated:
        contours.append(('core', 4, CORE))
    segments = []
    for name, kind, radius in contours:
        # Equal-area chords keep differences from the exact circle small.
        vertex = np.asarray(CENTER) + radial * radius / np.sqrt(np.sinc(2/sides))
        rows = [' '.join(f'{x:.14g}' for x in (*a, *b)) for a, b in zip(vertex, vertex[1:])]
        segments.append(f'Segment: {name} {kind}\nproperties: {kind} 1 0 1 0\n' + '\n'.join(rows))
    return ('Title: lossy round sample\n\n' + '\n\n'.join(segments)
            + f'\n\nIBCS_Resistances:\n\nDielectrics:\n1 {EPS.real} {EPS.imag} {MU.real} {MU.imag}\n')


def series(coated, pol):
    # Fourier harmonics of the scalar transmission problem, exp(+i omega t).
    # Apply Dirichlet (HH) or Neumann (VV) at the conductor if present.
    k = 2*np.pi*G*1e9/C0
    m = k*np.sqrt(EPS*MU)
    x = k*R
    n = np.arange(32)
    if coated:
        ratio = (special.jv(n,m*CORE)/special.yv(n,m*CORE) if pol == 'HH'
                 else special.jvp(n,m*CORE)/special.yvp(n,m*CORE))
        interior = special.jv(n,m*R) - ratio*special.yv(n,m*R)
        derivative = special.jvp(n,m*R) - ratio*special.yvp(n,m*R)
    else:
        interior, derivative = special.jv(n,m*R), special.jvp(n,m*R)
    admittance = m/k * derivative / (interior * (MU if pol == 'HH' else EPS))
    coeff = (admittance*special.jv(n,x)-special.jvp(n,x)) / (
            special.h2vp(n,x)-admittance*special.hankel2(n,x))
    phi = np.deg2rad(INC)[:,None]
    theta = np.deg2rad(OBS)[None,:]
    phase = k*(CENTER[0]*(np.cos(phi)+np.cos(theta)) + CENTER[1]*(np.sin(phi)+np.sin(theta)))
    terms = np.cos((theta-phi)[:,:,None]*n)*coeff*(-1.)**n
    return -4j*np.exp(1j*phase)*(terms[:,:,0]+2*terms[:,:,1:].sum(axis=2))


def rel(actual, ref):
    return float(np.max(np.abs(actual-ref))/np.max(np.abs(ref)))


def one(args):
    sys.path.insert(0, str(args.root.resolve()/'tools/GHOST'))
    from ghost_backend.execution import options
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod import fields, solver
    from ghost_backend.compressed.factor import CompressedFactor
    from ghost_backend.linalg.dense import DenseFactor
    fixture = f'{args.kind}-{args.sides}'
    source = args.out/(fixture+'.geo')
    source.write_text(circle_geometry(args.kind=='coated',args.sides))
    snap, base = load_geometry_snapshot(str(source),{})
    systems, factors = [], []
    prefix = args.out / f'{fixture}-p{args.degree}-{args.mode}'
    rec = dict(fixture=fixture, degree=args.degree, backend=args.mode, factors=factors, operators=systems)
    cfg = dict(options.automatic_run('bistatic')['execution_options'], factorization=args.mode,
               basis_order=args.degree,mesh_grading=False,assembly_threads=1,blas_threads=1)
    kw = dict(geometry_snapshot=snap, material_base_dir=base, geometry_units='meters', frequencies_ghz=[G],
              incidence_angles_deg=INC, observation_angles_deg=OBS)
    original = fields._solve_fields
    def measure(mesh, mat, *rest, **kwargs):
        ev = getattr(mat, 'evidence', {})
        systems.append(dict(kind=type(mat).__name__, unknowns=mat.shape[0], panels=len(mesh.elements),
                            interaction_lists=ev.get('interaction_lists'), far_bytes=ev.get('far_bytes'),
                            compressed_tiles=ev.get('compressed_tiles')))
        return original(mesh,mat,*rest,**kwargs)
    def constructor(cls):
        old = cls.__init__
        def wrap(factor, *rest, **kw):
            factors.append(type(factor).__name__)
            return old(factor,*rest,**kw)
        return wrap
    try:
        with ExitStack() as scope:
            scope.enter_context(patch.object(fields, '_solve_fields', measure))
            for cls in (DenseFactor,CompressedFactor):
                scope.enter_context(patch.object(cls,'__init__',constructor(cls)))
            with options.execution_scope(cfg, memory_budget_gib=4,limit_blas=True), options.cpu_allocation_scope(1):
                ans=run_fresh(solver.solve_bistatic_rcs_2d_survey,kw,cfg,'double',False,frequency_workers=1)
        arrays={}
        rec['channels']={}
        for pol in ('VV','HH'):
            md=ans['metadata']['channel_metadata'][pol]
            rows=ans['co_solved_samples'][pol]
            assert [(r['theta_inc_deg'],r['theta_scat_deg']) for r in rows]==[(i,o) for i in INC for o in OBS]
            arrays[pol]=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows]).reshape(len(INC),len(OBS))
            rec['channels'][pol]=dict(backend=md['linear_backend'],basis=md['polynomial_degree'],
                condition=md['condition_est_max'],residual=md['residual_norm_max'],quality=md['quality_gate']['passed'],
                versus_circle=rel(arrays[pol],series(args.kind=='coated',pol)))
        np.savez(prefix.with_suffix('.npz'),**arrays)
        rec['status']='published'
    except (ValueError, RuntimeError, MemoryError, AssertionError) as exc:
        rec.update(status='refused', reason=f'{type(exc).__name__}: {exc}')
    prefix.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(f'{prefix.name} {rec["status"]} {factors} {rec.get("reason","")}',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--rescore', action='store_true', help='Read existing fields and regenerate the summary.')
    parser.add_argument('--kind',choices=['dielectric','coated'])
    parser.add_argument('--degree',type=int)
    parser.add_argument('--sides',type=int)
    parser.add_argument('--mode',choices=['dense','compressed'])
    a=parser.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    if a.mode:
        return one(a)
    records=[]
    checks=[]
    for kind,sides,degrees in [('dielectric',96,(1,2,3)),('coated',96,(1,2,3)),
                                ('dielectric',384,(3,)),('coated',256,(2,)),('coated',512,(2,))]:
        for degree in degrees:
            fields={}
            pair=[]
            for mode in ('dense','compressed'):
                cmd=[sys.executable,__file__,'--root',str(a.root),'--out',str(a.out),
                     '--kind',kind,'--degree',str(degree),'--sides',str(sides),'--mode',mode]
                if not a.rescore:
                    subprocess.run(cmd,check=True)
                prefix=a.out/f'{kind}-{sides}-p{degree}-{mode}'
                rec=json.loads(prefix.with_suffix('.json').read_text())
                if rec.pop('validation_overlay', False):
                    raise ValueError('The summary must use public entry points without an admission override.')
                pair.append(rec)
                if rec['status']=='published':
                    with np.load(prefix.with_suffix('.npz')) as npz:
                        fields[mode]={k:npz[k] for k in ('VV','HH')}
            stats={'kind':kind,'sides':sides,'degree':degree,'runs':pair}
            if len(fields)==2:
                stats['same_mesh_error']={p:rel(fields['compressed'][p],fields['dense'][p]) for p in ('VV','HH')}
                stats['receiver_permutation_control'] = min(
                    rel(np.roll(fields['compressed'][p], 1, axis=1), fields['dense'][p]) for p in ('VV','HH'))
                stats['conjugation_control'] = min(
                    rel(fields['compressed'][p].conj(), fields['dense'][p]) for p in ('VV','HH'))
            # Tolerances are numerical equivalence on the same mesh and a separate
            # physical cross-check against the exact smooth circle.
            checked = (len(fields) == 2 and max(stats['same_mesh_error'].values()) < 1e-8
                       and min(stats['receiver_permutation_control'], stats['conjugation_control']) > 0.1
                       and all(ch['quality'] and ch['basis'] == degree and ch['versus_circle'] < 1e-3
                               for run in pair for ch in run['channels'].values()))
            compressed = pair[1]
            genuine = (len(compressed['factors']) == 2 and all(name in ('CompressedFactor', 'HMatrixFactor')
                       for name in compressed['factors']) and len(compressed['operators']) == 2
                       and all(op['kind'] != 'ndarray' for op in compressed['operators']))
            stats['passes'] = checked and genuine
            if sides > 96:
                stats['has_hierarchical_far_blocks'] = all(
                    op['kind'] == 'HMatrixOperator' and op['far_bytes'] and op['interaction_lists']
                    for op in compressed['operators']) and len(compressed['operators']) == 2
                if sides >= 384:
                    stats['passes'] = stats['passes'] and stats['has_hierarchical_far_blocks']
            records.append(stats)
            checks.append(stats['passes'])
            (a.out/'orders.json').write_text(json.dumps(dict(frequency_ghz=G, incidences=INC, receivers=OBS,
                metric='maximum complex difference per polarization divided by peak of reference field',
                same_mesh_tolerance=1e-8, circle_tolerance=1e-3, cases=records),indent=2)+'\n')
    if not all(checks):
        raise SystemExit('At least one order comparison failed; see orders.json.')

if __name__=='__main__':
    main()
