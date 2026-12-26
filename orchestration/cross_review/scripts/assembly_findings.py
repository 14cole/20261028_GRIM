"""The findings of the reviewer of the Assembly tab that need no window, repeated: assembly_findings.py NUMBER..."""
import json, os, sys, traceback, warnings, subprocess, shutil
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from tests.test_assembly_features import BuildFiles, WING_GEO, load, amplitude, write_lines, box, write_stl, GHZ, C0
from tests.test_assembly_grim import WingRecipes
from ghost_backend.assembly import workflow
from ghost_backend.assembly.expand_wing_sections import SectionExpansion
from ghost_backend.assembly.line_expansion import coefficients_from_2d
from ghost_backend.runs.inputs import load_geometry_snapshot


def fixture(cls=BuildFiles):
    t = cls('setUp'); t.setUp(); return t


def dbsm(f): return 10*np.log10(4*np.pi*abs(f)**2)


def f1():
    t = fixture(); els = tuple(float(e) for e in (5, 10, 15, 20, 25, 30, 45)); base = t.body('body.grim', np.array([240., 270., 300.]), els)
    part = {}
    for obl in (True, False):
        wing = t.wing(root=(.22, 0, 0), tip=(.54, 0, 0), oblique=obl)
        plan = t.plan(base, f'v{obl}.grim', line_locations_csv=None, line_datasets={}, surface_mesh=None, surface_units=None, shadow=False, nose_azimuth_deg=0., wings=[wing]); part[obl] = amplitude(t.features(plan))
        print('oblique', obl, 'warnings:', [w for w in map(str, plan.validation_warnings) if 'ing ' in w][:6])
        print('  record notes:', [w for w in map(str, plan.record_notes)][:6])
    # the stated rule: the section solved at f*cos(slant), worked out here from the 2-D solver's coefficients
    snap, _ = load_geometry_snapshot(str(t.dir/'wing.geo'), {}); k = 2*np.pi*GHZ*1e9/C0; solved = {}
    def rule(f, el):
        if f not in solved: c = coefficients_from_2d(snap, f, [0., 90., 180., 270.], geometry_units='meters'); solved[f] = np.array([-c.dA_tm[1], c.dA_te[1]])
        return solved[f]*.32*np.sinc(k*.32*np.cos(np.radians(el))/np.pi)*np.exp(2j*k*.38*np.cos(np.radians(el)))/(4*np.pi)
    print('level broadside to the wing from above would be', np.round(dbsm(rule(GHZ, 90.)), 1), 'dBsm (VV, HH)')
    for j, el in enumerate(els):
        slant = 90. - el; got = part[True][1, j, 0, :2]; plain = part[False][1, j, 0, :2]; text = f'elevation {el:4.0f} (slant {slant:4.1f}): saved VV, HH {np.round(dbsm(got), 1)} dBsm, without the correction {np.round(dbsm(plain), 1)}'
        for name, cap in (('stated rule', 0.), ('never below half', .5)):
            f = GHZ*max(np.cos(np.radians(slant)), cap)
            text += f' | {name}: no solve at 0 GHz' if f < 1e-3 else f' | saved against the {name} ({f:.3f} GHz): ' + ', '.join(f'{n} {20*np.log10(abs(g/x)):+.2f} dB {np.degrees(np.angle(g/x)):+.1f} deg' for n, g, x in zip(('VV', 'HH'), got, rule(f, el)))
        print(text)


def f2():
    t = fixture(); base = t.body('body.grim', np.arange(0., 360., 30.), (0., 45.)); out = {}
    for left in (-.16, -.158, -.18, -.17, -.10):
        write_lines(t.dir/'lines.csv', [['gap', 'seam', 1, left, 0, .1, .18, 0, .1, 0, 0, 1, 0, 0, 1]])
        try:
            plan = t.plan(base, f'v{left}.grim', line_response_settings={'seam': {'mirror': True}}); f = amplitude(t.features(plan)); out[left] = f[0, 1, 0, 0]
            print(left, 'builds: lines', [(r['line_id'], r.get('mirror_of')) for r in plan.line_records], '| level at az 0, el 45:', round(float(dbsm(out[left])), 2), '| warnings', [w[:160] for w in map(str, plan.validation_warnings) if 'mirror' in w.lower() or 'image' in w.lower()])
        except ValueError as e: print(left, 'refused:', str(e)[:230])
    # both halves with an id of their own
    write_lines(t.dir/'lines.csv', [['short', 'seam', 1, -.16, 0, .1, .16, 0, .1, 0, 0, 1, 0, 0, 1], ['end', 'seam', 1, .16, 0, .1, .18, 0, .1, 0, 0, 1, 0, 0, 1]])
    plan = t.plan(base, 'halves.grim', line_response_settings={'seam': {'mirror': True}}); f = amplitude(t.features(plan)); print('split by hand:', [(r['line_id'], r.get('mirror_of')) for r in plan.line_records], round(float(dbsm(f[0,1,0,0])), 2))


def f3():
    from GRIM_Backend.assembly.response_comparison import _nearest
    a = np.arange(0., 361, 30.); print('0:360:30, asked -> shown:', {x: _nearest(a, x) for x in (359., 360., 345.1, 330., 1., 0., -1., 361.)})
    a = np.arange(-180., 181, 30.); print('-180:180:30:', {x: _nearest(a, x) for x in (179., 180., -179., -180., 181.)})
    near = lambda az, x: float(az[np.lexsort((abs(az-x), np.round(abs((az-x+180.) % 360.-180.), 9)))[0]])
    for a in (np.arange(0., 361, 30.), np.arange(-180., 181, 30.)): print('with the plain distance on a tie:', {x: near(a, x) for x in (359., 360., 1., 0., -1., 361., 179., 180., -179., -180., 181., 270., -90.)})


def f4():
    from GRIM_Backend.assembly.response_comparison import read_response_cut
    t = fixture(); full = t.body('body3.grim', np.arange(0., 360., 30.))
    def relabel(names, cols):
        def change(p):
            p['polarizations'] = np.array(names)
            for key in ('rcs_amp_real', 'rcs_amp_imag', 'rcs_power', 'rcs_phase'):
                if key in p: p[key] = np.asarray(p[key])[..., cols]
        return change
    for name, names, cols in (('one HV', ['VV', 'HH', 'HV'], [0, 1, 2]), ('one VH', ['VV', 'HH', 'VH'], [0, 1, 2]), ('VH and HV', ['VV', 'HH', 'VH', 'HV'], [0, 1, 2, 2])):
        body = t.rewrite(full, f'{name}.grim', relabel(names, cols)); plan = t.plan(body, f'v {name}.grim'); t.features(plan)
        for label, path in (('whole', plan.output_path), ('added parts', plan.features_only_output_path), ('body', body)):
            print(name, '|', label, list(map(str, load(path)['polarizations'])), end=' ')
            for q in map(str, load(plan.output_path)['polarizations']):
                if q in ('VV', 'HH'): continue
                try: az, db = read_response_cut(str(path), frequency=GHZ, elevation=0., polarization=q); print(f'| {q}: peak {np.max(db):.1f} dBsm', end=' ')
                except Exception as e: print(f'| {q}: {type(e).__name__}: {str(e)[:90]}', end=' ')
            print()


def f5():
    t = fixture(WingRecipes); env = dict(os.environ, PYTHONPATH=os.environ['TREE'] + os.pathsep + os.path.join(os.environ['TREE'], 'tools', 'GHOST')); sums = {}
    for name, out, options in (('both', 'x_vehicle.grim', {}), ('without top', 'x.grim', dict(excluded_line_ids=['top']))):
        try: values = t.values(wings=[], output_grim=out, **options)
        except TypeError as e: print(e); import dataclasses; from GRIM_Backend.assembly.model import FeatureAssemblyValues as V; print([f.name for f in dataclasses.fields(V)]); return
        r = t.save(values, f'{out}.assembly.json'); p = subprocess.run([sys.executable, '-m', 'GRIM_Backend.assembly.headless', 'run', str(r)], cwd=str(t.dir), env=env, capture_output=True, text=True)
        print(name, '-> exit', p.returncode, [x for x in (p.stdout + p.stderr).splitlines() if 'parts' in x.lower() or 'overw' in x.lower() or 'exist' in x.lower()][:4], sorted(x.name for x in t.dir.glob('x*.grim')))
        body, whole, parts = (amplitude(load(t.dir/n)) for n in ('body.grim', out, 'x_parts.grim')); sums[out] = whole
        print('   vehicle - body - x_parts:', abs(whole - body - parts).max())
    body, parts = amplitude(load(t.dir/'body.grim')), amplitude(load(t.dir/'x_parts.grim')); print('afterwards, first vehicle - body - x_parts:', abs(sums['x_vehicle.grim'] - body - parts).max())


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try:
        with warnings.catch_warnings(): warnings.simplefilter('ignore'); globals()['f'+n]()
    except Exception: traceback.print_exc()
