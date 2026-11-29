"""Test one previous-frequency LU as a preconditioner in a fresh fixed-mesh GHOST job."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time

import numpy as np
from scipy.linalg import lu_factor, lu_solve

p = argparse.ArgumentParser()
p.add_argument('checkout', type=Path)
p.add_argument('output', type=Path)
p.add_argument('method', choices=['direct', 'anchor', 'production'])
p.add_argument('scratch', type=Path, help='Per-run raw currents for comparison; never read by a solve')
args = p.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
args.scratch.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(args.checkout.resolve() / 'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import fields, solver
from ghost_backend.twod.formulations import dielectric

clock = time.perf_counter
freqs = [4., 4.000004, 4.004, 4.04, 4.8]
angles = np.arange(-90., 91.)
cap = 4
relative_limit, backward_limit = 1.e-11, 3.e-14
anchors = {}
records = []
track = {}
outputs = {}
raw_currents = {}
raw_errors = {}
mesh_ids = set()
assembly = dielectric.assemble_system

def assemble(mesh, infos, pol, *a, **kw):
    global track
    assert pol not in [r['pol'] for r in records if r['GHz'] == freq]
    coords = np.array([node.xy for node in mesh.nodes])
    elements = np.array([element.node_ids for element in mesh.elements])
    mesh_id = hashlib.sha256(coords.tobytes()+elements.tobytes()).hexdigest()
    mesh_ids.add(mesh_id)
    start = clock()
    matrix = assembly(mesh, infos, pol, *a, **kw)
    track = dict(GHz=freq, pol=pol, n=matrix.shape[0], panels=len(mesh.elements),
                 mesh=mesh_id, assembly=clock()-start, lu=0., triangular=0., validate=0.,
                 corrections=0, triangular_calls=0, histories=[], fallback=False)
    records.append(track)
    return matrix

dielectric.assemble_system = assemble
def factor(a):
    start = clock()
    f = lu_factor(np.array(a, order='F', copy=True), overwrite_a=True, check_finite=False)
    track['lu'] += clock()-start
    return f
def inverse(f, b):
    start = clock()
    x = lu_solve(f, b, check_finite=False)
    track['triangular'] += clock()-start
    track['triangular_calls'] += 1
    return x

class Experiment:
    def __init__(self, a, diagnostics, label, **kwargs):
        self.a = a
        self.checkpoint = kwargs.get('checkpoint') or (lambda: None)
        self.event = {}
        self.uses_anchor = freq != freqs[0] and args.method == 'anchor'
        self.lu = anchors[track['pol']] if self.uses_anchor else factor(a)
        if freq == freqs[0] and args.method == 'anchor':
            anchors[track['pol']] = self.lu
        start = clock()
        self.anorm = np.linalg.norm(a, np.inf)
        track['validate'] += clock()-start
    def solve(self, rhs):
        t = clock()
        bn = np.linalg.norm(rhs, axis=0)
        bi = np.max(np.abs(rhs), axis=0)
        track['validate'] += clock()-t
        def errors(x):
            t = clock()
            residual = rhs - self.a @ x
            rel = np.linalg.norm(residual, axis=0)/bn
            back = np.max(np.abs(residual), axis=0)/(self.anorm*np.max(np.abs(x), axis=0)+bi)
            track['histories'].append([float(np.max(rel)), float(np.max(back))])
            track['validate'] += clock()-t
            return residual, rel, back
        def passed(rel, back):
            return np.all(rel <= relative_limit) and np.all(back <= backward_limit)
        x = inverse(self.lu,rhs)
        r,rel,back = errors(x)
        if self.uses_anchor:
            while not passed(rel,back) and track['corrections'] < cap:
                before = np.max(rel)
                x += inverse(self.lu,r)
                r,rel,back = errors(x)
                track['corrections'] += 1
                if not np.isfinite(rel).all() or np.max(rel) >= .8*before:
                    break
            if not passed(rel,back):
                track['fallback'] = True
                x = inverse(factor(self.a),rhs)
                r,rel,back = errors(x)
        assert passed(rel,back), (freq,track)
        self.relative_residual = rel
        name = f'{freq:.6f}-{track["pol"]}'
        raw_currents[name] = x
        raw_errors[name+'_relative'] = rel
        raw_errors[name+'_backward'] = back
        return x
    def restore_original(self):
        pass  # This experiment leaves the original physical matrix intact.
    def close(self):
        pass

class Production(fields.DenseFactor):
    def __init__(self,*a,**kw):
        t = clock()
        super().__init__(*a,**kw)
        track['production_factor_setup'] = clock()-t
    def solve(self,rhs):
        t = clock()
        x = super().solve(rhs)
        track['production_solve'] = clock()-t
        name = f'{freq:.6f}-{track["pol"]}'
        raw_currents[name] = x
        raw_errors[name+'_relative'] = self.relative_residual.copy()
        return x

fields.DenseFactor = Production if args.method == 'production' else Experiment
here = Path(__file__).resolve().parent
geometry_start = clock()
geometry = build_geometry_snapshot(*parse_geometry((here/'bean.geo').read_text()))
geometry_time = clock()-geometry_start
rows = []
opts = dict(assembly_threads=1, blas_threads=1, mesh_strategy='global', basis_order=1,
            factorization='dense', rhs_compression='off', angle_batch_size=256)
for freq in freqs:
    t, cpu = clock(), time.process_time()
    public = args.method == 'production'
    with cpu_allocation_scope(1):
        result = solver.solve_monostatic_rcs_2d(geometry,[freq],list(angles),geometry_units='meters',
            compute_condition_number=public, strict_quality_gate=public, execution_options=opts)
    elapsed, c = clock()-t, time.process_time()-cpu
    md = result['metadata']
    if public:
        assert md['quality_gate']['passed']
    assert len(raw_currents)==2, list(raw_currents)
    for name,x in raw_currents.items():
        assert x.shape==(1152,len(angles)) and np.isfinite(x).all()
        np.save(args.scratch/(name+'.npy'),x)
    raw_currents.clear()
    row = dict(GHz=freq, wall=elapsed, cpu=c, peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
               channels=sorted(result['co_solved_samples']))
    assert row['channels']==['HH','VV']
    rows.append(row)
    for ch,samples in result['co_solved_samples'].items():
        arr=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in samples])
        assert arr.shape==(len(angles),) and np.isfinite(arr).all()
        outputs[f'{freq:.6f}-{ch}']=arr
    print(args.method, freq, round(elapsed,3), [r['histories'] for r in records[-2:]], flush=True)

assert len(mesh_ids)==1 and len(records)==2*len(freqs)
np.savez_compressed(args.output/'fields.npz',**outputs)
np.savez_compressed(args.output/'original_errors.npz',**raw_errors)
stats = dict(method=args.method, rows=rows, stages=records, geometry_time=geometry_time,
             retained_anchor_bytes=sum(arr.nbytes for lu in anchors.values() for arr in lu),
             max_corrections=cap, relative_limit=relative_limit, backward_limit=backward_limit,
             cpu_affinity=sorted(os.sched_getaffinity(0)), frequencies_GHz=freqs,
             angles=list(angles), options=opts, python=sys.version, numpy=np.__version__)
(args.output/'stats.json').write_text(json.dumps(stats, indent=2)+'\n')
