"""Record actual panel endpoints and typed backend failures, with no numerical interventions."""
import hashlib
import json
import runpy
import sys
import time
from functools import wraps
from pathlib import Path

driver, root, geo, frequency, output, *extra = sys.argv[1:]
sys.path.insert(0, str(Path(root).resolve() / 'tools/GHOST'))
import numpy as np
from ghost_backend.execution.options import current_options
from ghost_backend.twod import solver

def record(event, **data):
    with Path(output + '.events.jsonl').open('a') as stream:
        print(json.dumps(dict(t=time.monotonic(), event=event, **data)), file=stream)

original_qualify = solver._qualify_panel_lengths
@wraps(original_qualify)
def qualify(mesh, *args, **kwargs):
    opts = current_options() or {}
    h = hashlib.sha256()
    for e in mesh.elements:
        h.update(np.asarray([e.p0, e.p1], dtype='<f8').tobytes())
        h.update(str(e.primitive_key).encode() + b'\x00')
    record('mesh', panels=len(mesh.elements), nodes=len(mesh.nodes), mode=opts.get('factorization'), degree=opts.get('basis_order'), digest=h.hexdigest())
    return original_qualify(mesh, *args, **kwargs)
solver._qualify_panel_lengths = qualify

original_channel = solver.solve_monostatic_rcs_2d_single_polarization
@wraps(original_channel)
def channel(*args, **kwargs):
    opts = current_options() or {}
    info = dict(pol=kwargs.get('polarization'), mode=opts.get('factorization'), degree=opts.get('basis_order'))
    record('channel_start', **info)
    try:
        value = original_channel(*args, **kwargs)
    except Exception as error:
        record('channel_fail', exception=type(error).__name__, reason=str(error), **info)
        raise
    # The public scalar-angle fields permit an independent Dense comparison
    # for every degree, including a channel that passed before later refinement.
    n = value['metadata'].get('panel_count')
    rows = value['samples']
    field = np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in rows])
    suffix = f".p{info['degree']}.{info['mode']}.{info['pol']}.{n}.npz"
    np.savez(output + suffix, field=field)
    record('channel_success', **info)
    return value
solver.solve_monostatic_rcs_2d_single_polarization = channel
# Observe the first and successive backward errors per production refinement,
# only during the condition probe. Keep no references to solver arrays.
from ghost_backend.compressed.factor import CompressedFactor
from contextvars import ContextVar
sequence = ContextVar('condition_refinement_calls', default=None)
original_refine = CompressedFactor._refine
@wraps(original_refine)
def refine(self, rhs, trans):
    if getattr(self, '_solve_phase', '') != 'condition_probe':
        return original_refine(self, rhs, trans)
    token = sequence.set([])
    try:
        return original_refine(self, rhs, trans)
    finally:
        vals = sequence.get()
        if vals:
            record('refine', nodes=int(self.a.n), trans=int(trans), first=vals[0], second=vals[1] if len(vals)>1 else None, last=vals[-1], readings=len(vals))
        sequence.reset(token)
CompressedFactor._refine = refine
original_errors = CompressedFactor._backward_errors
@wraps(original_errors)
def errors(self, *args, **kwargs):
    value = original_errors(self, *args, **kwargs)
    current = sequence.get()
    if current is not None:
        current.append(float(np.max(value[0])))
    return value
CompressedFactor._backward_errors = errors
sys.argv = [driver, root, geo, frequency, output, *extra]
runpy.run_path(driver, run_name='__main__')
