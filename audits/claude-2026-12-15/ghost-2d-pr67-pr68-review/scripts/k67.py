"""Checkpoint identity, option scoping, cancellation and failure behaviour of the coating option. usage: k67.py GHOST_ROOT OUT.json"""
import json, os, sys, threading
import numpy as np
root, out = sys.argv[1:3]; os.chdir(root); sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.checkpoints import input_identity
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
try: from ghost_backend.execution.options import coating_potential
except ImportError: coating_potential = None
def cylinder(n, material='9 -1.5 2.5 -1.2'):
    t = -2*np.pi*np.arange(n)/n; u = np.column_stack((np.cos(t), np.sin(t))); lines = ['Title: c']
    for name, kind, radius in [('outer', 3, .14), ('core', 4, .098)]:
        lines.extend(['Segment: ' + name, 'properties: %d 1 0 1 0' % kind])
        for a, b in zip(u, np.roll(u, -1, axis=0)): lines.append(' '.join('%.14g' % x for x in radius*np.r_[a, b]))
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '1 ' + material, ''])))
rep = {}; snap = cylinder(128); args = dict(geometry_snapshot=snap, frequencies_ghz=[1.], elevations_deg=[0.])
def ident(mode):
    if mode is None: os.environ.pop('GHOST_2D_COATING_POTENTIAL', None)
    else: os.environ['GHOST_2D_COATING_POTENTIAL'] = mode
    try: return str(input_identity(args, {}, 'double', False))[:80]
    except Exception as exc: return 'ERR %s %s' % (type(exc).__name__, exc)
rep['identity'] = {str(m): ident(m) for m in (None, '', 'standard', 'STANDARD ', 'absorbing', 'Absorbing')}
rep['identity_3d_kind'] = {}
for m in ('standard', 'absorbing'):
    os.environ['GHOST_2D_COATING_POTENTIAL'] = m
    try: rep['identity_3d_kind'][m] = str(input_identity(args, {}, 'double', False, solver_kind='3d'))[:80]
    except Exception as exc: rep['identity_3d_kind'][m] = 'ERR %s' % type(exc).__name__
def run(mode, abort=None, change_mid=None, **kw):
    os.environ['GHOST_2D_COATING_POTENTIAL'] = mode
    try:
        with execution_scope(dict(basis_order=1, assembly_threads=1, blas_threads=1, mesh_strategy='global', factorization='dense'), limit_blas=True):
            if change_mid: os.environ['GHOST_2D_COATING_POTENTIAL'] = change_mid
            r = solve_monostatic_rcs_2d(snap, [1.], [0., 40.], geometry_units='meters', compute_condition_number=True, abort_event=abort, **kw)
        f = [complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']]
        return dict(used=r['metadata'].get('absorbing_coating_used', 'absent'), f=[[z.real, z.imag] for z in f])
    except BaseException as exc: return dict(error='%s: %s' % (type(exc).__name__, str(exc)[:160]))
rep['standard'] = run('standard'); rep['absorbing'] = run('absorbing')
rep['invalid_value'] = run('lossy'); rep['changed_inside_scope_to_standard'] = run('absorbing', change_mid='standard'); rep['changed_inside_scope_to_invalid'] = run('absorbing', change_mid='nonsense')
ev = threading.Event(); ev.set(); rep['abort_preset_standard'] = run('standard', abort=ev); rep['abort_preset_absorbing'] = run('absorbing', abort=ev)
rep['frozen_inside_scope'] = rep['changed_inside_scope_to_standard'].get('f') == rep['absorbing'].get('f')
os.environ['GHOST_2D_COATING_POTENTIAL'] = 'standard'
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: (v if 'f' not in (v if isinstance(v, dict) else {}) else dict(used=v['used'])) for k, v in rep.items()}, indent=0)[:2500])
