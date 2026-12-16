"""One coated-body solve in a fresh process: standard, absorbing, or an in-memory sign variant of the bounded-coating couplings.
usage: c74.py GHOST_ROOT OUT.json key=value ...
  shape=cyl|ecc|egg|square|star|file|gen (gen: outer=SPEC cores=SPEC+SPEC..., see gcurve)  scale=geometry scale factor   a=core radius  b=outer radius  n=panels per closed curve of the polygon  dx,dy=core offset  orient=cw|ccw|mixed
  file=PATH (shape=file or egg)  mat="er ei mr mi" (overrides the Dielectrics line; or NAME.csv with table=...)  table="f_hz,er,ei,mr,mi;..."
  f=GHz[,GHz]  degree=1  ppw=N  method=dense|compressed|auto  step=5 (monostatic azimuth step)  bistatic=STEP  strict=0|1  threads=1
  variant=standard|absorbing|core|flip_both|flip_core|flip_outer   (flip_* patch couplings() in memory, starting from standard, ignoring the eligibility screen)
  env=NAME:VALUE;...   save=fields.npz
Nothing in the product tree is modified."""
import hashlib, json, os, resource, sys, tempfile, time, warnings
import numpy as np
root, out = sys.argv[1:3]; kw = dict(a.split('=', 1) for a in sys.argv[3:])
variant = kw.get('variant', 'standard')
os.environ['GHOST_2D_COATING_POTENTIAL'] = variant if variant in ('absorbing', 'core') else 'standard'
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
has_flag = os.path.exists(os.path.join(root, 'tests', 'test_twod_coating_potential.py'))
if not has_flag: os.environ.pop('GHOST_2D_COATING_POTENTIAL', None)
os.chdir(root); sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
from ghost_backend.twod.formulations import combined_regions as cr

def curve(shape, radius, n, cx=0., cy=0., sign=-1):
    t = sign*2*np.pi*np.arange(n)/n
    if shape == 'square':   # sharp corners: superellipse limit, |x|,|y| <= radius
        c, s = np.cos(t), np.sin(t); m = np.maximum(abs(c), abs(s)); p = np.column_stack((c/m, s/m))*radius
    elif shape == 'star':   # smooth, non-convex, asymmetric
        r = radius*(1+.22*np.cos(3*t+.4)+.08*np.sin(5*t)); p = np.column_stack((r*np.cos(t), .8*r*np.sin(t)))
    else: p = radius*np.column_stack((np.cos(t), np.sin(t)))
    return p+[cx, cy]
def gcurve(spec, n, scale):
    """NAME:p1:p2:...  ell:ax:ay:cx:cy:rot_deg | kite:size:cx:cy:rot | star:radius:cx:cy | sq:half:cx:cy | rect:hx:hy:cx:cy:rot ; clockwise order"""
    p = spec.split(':'); name = p[0]; v = [float(x) for x in p[1:]] + [0.]*6; t = -2*np.pi*np.arange(n)/n
    if name == 'ell': q = np.column_stack((v[0]*np.cos(t), v[1]*np.sin(t))); c = v[2:4]; rot = v[4]
    elif name == 'kite': q = v[0]*np.column_stack((np.cos(t)+.65*np.cos(2*t)-.65, 1.5*np.sin(t))); c = v[1:3]; rot = v[3]
    elif name == 'star': r = v[0]*(1+.22*np.cos(3*t+.4)+.08*np.sin(5*t)); q = np.column_stack((r*np.cos(t), .8*r*np.sin(t))); c = v[1:3]; rot = 0.
    elif name in ('sq', 'rect'):
        hx, hy = (v[0], v[0]) if name == 'sq' else v[:2]; c = v[1:3] if name == 'sq' else v[2:4]; rot = 0. if name == 'sq' else v[4]
        per = 4*(hx+hy); s_ = (np.arange(n)+.5)/n*per; q = []
        for u in s_:                                   # equal arc length, clockwise from the top-right corner going down
            if u < 2*hy: q.append((hx, hy-u))
            elif u < 2*hy+2*hx: q.append((hx-(u-2*hy), -hy))
            elif u < 4*hy+2*hx: q.append((-hx, -hy+(u-2*hy-2*hx)))
            else: q.append((-hx+(u-4*hy-2*hx), hy))
        q = np.array(q)
    else: raise ValueError(spec)
    a = np.deg2rad(rot); q = q@np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + c
    return q*scale
def text_of(kw):
    shape = kw.get('shape', 'cyl'); mat = kw.get('mat', '9 -1.5 2.5 -1.2').replace(',', ' '); scale = float(kw.get('scale', 1))
    if shape in ('file', 'egg'):
        lines = open(kw['file']).read().replace('\r', '').split('\n'); i = lines.index('Dielectrics:')
        if 'mat' in kw: lines[i+1] = '1 ' + mat
        if scale != 1:
            for j, l in enumerate(lines[:i]):
                w = l.split()
                if len(w) == 4:
                    try: lines[j] = ' '.join('%.17g' % (float(x)*scale) for x in w)
                    except ValueError: pass
        return '\n'.join(lines)
    n = int(kw.get('n', 128)); lines = ['Title: coated ' + shape]; curves = []
    if shape == 'gen':
        curves = [('outer', 3, gcurve(kw['outer'], int(kw.get('nouter', n)), scale))] + [('core%d' % i, 4, gcurve(c, int(kw.get('ncore%d' % i, n)), scale)) for i, c in enumerate(kw['cores'].split('+'))]
    else:
        a, b = float(kw.get('a', .098)), float(kw.get('b', .14)); orient = kw.get('orient', 'cw')
        so, sc = dict(cw=(-1, -1), ccw=(1, 1), mixed=(-1, 1), mixed2=(1, -1))[orient]
        for name, kind, radius, sign, cx, cy in [('outer', 3, b, so, 0., 0.), ('core', 4, a, sc, float(kw.get('dx', 0)), float(kw.get('dy', 0)))][:1 if kw.get('core') == '0' else 2]:
            curves.append((name, kind, curve(shape if shape != 'ecc' else 'cyl', radius, n, cx, cy, sign)*scale))
    perims = {}
    for name, kind, p in curves:
        lines.extend(['Segment: ' + name, 'properties: %d 1 0 1 0' % kind]); perims[name] = float(np.sum(np.hypot(*(np.roll(p, -1, axis=0)-p).T)))
        x_, y_ = p.T; perims[name+'_area'] = float(abs(.5*np.sum(x_*np.roll(y_, -1)-y_*np.roll(x_, -1))))
        for u, v in zip(p, np.roll(p, -1, axis=0)): lines.append(' '.join('%.17g' % x for x in np.r_[u, v]))
    kw['_perims'] = perims
    return '\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '1 ' + mat, ''])
directory = None
if 'table' in kw:
    directory = tempfile.mkdtemp(); open(os.path.join(directory, kw['mat']), 'w').write('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n' + kw['table'].replace(';', '\n') + '\n')
snapshot = build_geometry_snapshot(*parse_geometry(text_of(kw))); perims = kw.pop('_perims', {})
if 'ppw' in kw:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
seen = {}
if variant.startswith('flip_'):
    original = cr.couplings
    def patched(mesh, layout):
        if 'combined_couplings' in layout: return layout['combined_couplings']
        result = original(mesh, layout); interfaces = layout['ifaces']
        cores = [i for i, f in enumerate(interfaces) if min(f['r_m'], f['r_p']) < 0]
        for (mi, rid) in list(result):
            if layout['region_props'][rid]['has_incident']: continue
            core = mi in cores
            if variant == 'flip_both' or (variant == 'flip_core' and core) or (variant == 'flip_outer' and not core):
                result[mi, rid] = -result[mi, rid]; seen[str((mi, rid, 'core' if core else 'outer'))] = True
        return result
    cr.couplings = patched
freqs = [float(x) for x in kw.get('f', '1').split(',')]; angles = np.arange(0., 360., float(kw.get('step', 5.))).tolist(); threads = int(kw.get('threads', 1))
options = dict(basis_order=int(kw.get('degree', 1)), mesh_strategy='global', factorization=kw.get('method', 'dense'), assembly_threads=threads, blas_threads=threads)
rep = dict(kw=kw, perims=perims, variant=variant, tree=os.path.basename(os.path.dirname(os.path.dirname(root))), error=None); t0 = time.perf_counter()
try:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with execution_scope(options, limit_blas=True):
            common = dict(material_base_dir=directory, geometry_units=kw.get('units', 'meters'), compute_condition_number=True, strict_quality_gate=kw.get('strict', '0') == '1')
            if 'bistatic' in kw: r = solve_bistatic_rcs_2d(snapshot, freqs, angles, np.arange(0., 360., float(kw['bistatic'])).tolist(), **common)
            else: r = solve_monostatic_rcs_2d(snapshot, freqs, angles, **common)
    m = r['metadata']; s = r['samples']
    f = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]); pol = [x['polarization'] for x in s]
    def find(o, name, acc):
        if isinstance(o, dict):
            for k_, v_ in o.items():
                if k_ == name: acc.append(v_)
                find(v_, name, acc)
        elif isinstance(o, list):
            for v_ in o: find(v_, name, acc)
        return acc
    cf = m.get('compressed_factors') or []
    rep.update(dofs=m.get('dense_largest_system'), backend=m.get('linear_backend'), gate={c: dict(passed=v.get('passed'), condition=(v.get('values') or {}).get('condition_est_max'), residual=(v.get('values') or {}).get('residual_norm_max'), violations=v.get('violations')) for c, v in ((m.get('quality_gate') or {}).get('channels') or {}).items()}, gate_passed=(m.get('quality_gate') or {}).get('passed'), condition_max=m.get('condition_est_max'),
               conditions=find(m, 'condition_estimate', [])[:8] or find(m, 'condition_est', [])[:8], used=m.get('core_coating_used', m.get('absorbing_coating_used')),
               used_per_frequency=[(x.get('metadata') or {}).get('core_coating_used', (x.get('metadata') or {}).get('absorbing_coating_used')) for x in (m.get('frequency_metadata') or [])],
               stages=(m.get('runtime_profile') or {}).get('stage_seconds'), finite=bool(np.isfinite(f).all()), pols=sorted(set(pol)), samples=len(s), sample_keys=sorted(s[0].keys()),
               sha=hashlib.sha256(f.tobytes()).hexdigest(), warnings=sorted({str(w.message)[:200] for w in caught})[:6], meta_keys=sorted(m.keys()),
               residual=find(m, 'max_backward_error', [])[:4], max_rank=max([((x.get('compressed') or {}).get('max_rank') or 0) for x in cf] or [0]),
               inverse_rank=max([p.get('max_rank', 0) for x in cf for p in (x.get('preconditioners') or [])] or [0]),
               retained=[(x.get('compressed') or {}).get('retained_bytes') for x in cf], coefficients=[(x.get('compressed') or {}).get('geometry_coefficients') for x in cf],
               operators=[(x.get('compressed') or {}).get('operator') for x in cf], patched=sorted(seen))
    if 'save' in kw:
        extra = {k: np.array([x.get(k) for x in s]) for k in ('frequency_ghz', 'theta_inc_deg', 'theta_scat_deg', 'elevation_deg', 'azimuth_deg') if k in s[0]}
        np.savez(kw['save'], fields=f, pol=np.array(pol), **extra)
except Exception as exc:
    rep['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:400])
ru = resource.getrusage(resource.RUSAGE_SELF)
rep.update(seconds=time.perf_counter()-t0, cpu_seconds=ru.ru_utime+ru.ru_stime, peak_mib=ru.ru_maxrss/1024)
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('stages', 'meta_keys', 'kw')})[:1500])
