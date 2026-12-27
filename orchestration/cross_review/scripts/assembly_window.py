"""Assembly findings 3, 4, 6, 7 and 8 in the tab itself: assembly_window.py NUMBER..."""
import os, sys, traceback, warnings, io, contextlib
from unittest import mock
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'reviews', 'UPD-097'))
import numpy as np
import tests.test_assembly_grim as g
import new_lines
from tests.test_assembly_features import load, amplitude, write_lines, box, write_stl, GHZ
warnings.simplefilter('ignore')


def tab(cls=g.PanelGuidance):
    t = cls('setUp'); t.setUp(); return t


def ready(t, body):
    t.pick(t.panel.base_picker, body); t.pick(t.panel.surface_picker, t.dir/'box.stl'); t.units(t.panel.surface_units)
    t.units(t.panel.coordinate_units); new_lines.add(t.panel, t.dir/'lines.csv', t.wait)          # before and since UPD-119
    if any(not p.response for p in t.panel.vehicle_parts() if p.kind == 'line'): t.drop('seam.grim')
    t.panel.build_button.click(); t.wait(); return t.results


def change(polarizations=None, cols=None, ends=None):
    def do(p):
        f = amplitude(p)
        if cols is not None: f = f[..., cols]; p['polarizations'] = np.array(polarizations)
        if ends: f[0, :, :, 0], f[-1, :, :, 0] = ends
        p['rcs_amp_real'], p['rcs_amp_imag'] = f.real, f.imag; p['rcs_power'] = (4*np.pi*abs(f)**2).astype(np.float32); p['rcs_phase'] = np.angle(f).astype(np.float32)
    return do


def rows(r): return [(x['label'], round(float((x['statistics'] or {}).get('peak', np.nan)), 1) if x['statistics'] else None) for x in r._rows]


def f3():
    t = tab(); body = t.rewrite(t.body('b0.grim', np.arange(0., 361, 30.)), 'body.grim', change(ends=(.01, .02))); r = ready(t, body); page = t.workspace.interference_page if hasattr(t.workspace, 'interference_page') else None
    pages = [w for w in t.workspace.findChildren(g.interference_page.InterferencePage)]; page = pages[0]
    r._queue((GHZ, 0., 'VV')) if hasattr(r, '_queue') else None; t.wait(); print('rows', rows(r)); sent = []
    r.parts_changed.connect(lambda parts, text: sent.append(parts))
    for a in (359., 360., 330.):
        r.choose_angle(a); t.app.processEvents(); p = sent[-1]; print('asked', a, '-> shown', p['azimuth'], round(float(10*np.log10(4*np.pi*abs(p['rows'][0]['field'])**2)), 1), 'dBsm')
    page.azimuth.setValue(330.); t.app.processEvents(); page.azimuth.stepBy(1); t.app.processEvents(); print('one step up from 330 on the page:', page.azimuth.value(), '| again:', end=' '); page.azimuth.stepBy(1); t.app.processEvents(); print(page.azimuth.value())


def f4():
    for name, names, cols in (('body with one HV', ['VV', 'HH', 'HV'], [0, 1, 2]), ('body with VH and HV', ['VV', 'HH', 'VH', 'HV'], [0, 1, 2, 2])):
        t = tab(); body = t.rewrite(t.body('b0.grim', np.arange(0., 360, 30.)), 'body.grim', change(names, cols)); r = ready(t, body); sent = []; r.parts_changed.connect(lambda parts, text: sent.append((parts, text)))
        for q in ('VV', *names[2:], 'VH'):
            if q not in list(map(str, r._last_result['axes'][3])): print(name, q, 'not offered; offered', list(map(str, r._last_result['axes'][3]))); continue
            r._queue((GHZ, 0., q)); t.wait(); p, text = sent[-1] if sent else (None, ''); print(f'{name} | {q}: rows {rows(r)} | errors {r._last_result["errors"]} | status: {r.status.text()[:200]!r} | Interference: {[(x["label"], round(float(10*np.log10(4*np.pi*max(abs(x["field"]), 1e-30)**2)), 1)) for x in p["rows"]] if p else text}')


def f6():
    for names in (('a.grim', 'b.grim', 'seam.grim'), ('a.grim', 'b.grim')):
        t = tab(); [t.body(n, np.arange(0., 360, 30.)) for n in ('a.grim', 'b.grim')]; said = []
        import GRIM_Backend.assembly.vehicle_ui as v
        with mock.patch.object(v, 'QMessageBox', create=True) as box_:
            for kind in ('warning', 'information', 'critical', 'question'): getattr(box_, kind).side_effect = lambda *a, **k: said.append([str(x) for x in a if isinstance(x, str)])
            try: t.drop(*names)
            except Exception as e: said.append([f'{type(e).__name__}: {e}'])
        print(names, '| said', said, '| status:', t.panel.status_label.text()[:300], '| next step:', t.next_step[:160], '| body:', t.panel.base_picker.path())


def f7():
    t = g.ScenePicking('setUp'); t.setUp()
    for order in ((-.1, .1), (.1, -.1)):
        w, canvas, pick = t.scene(point_locations_cad_m={'bolt': np.array([[0, 0, z] for z in order])}, point_placement_ids={'bolt': tuple('lower' if z < 0 else 'upper' for z in order)})
        for elev in (90, -90):
            canvas.axes.set_proj_type('ortho'); canvas.axes.view_init(elev=elev, azim=-90); canvas.draw(); print('CSV order', order, 'seen from', 'above' if elev > 0 else 'below', '->', pick([0, 0, .1]))
    # how often would two points lie within a click of each other on the screen, on a real body? seen at a slant they are apart
    canvas.axes.view_init(elev=20, azim=-60); canvas.draw(); print('from a slant:', pick([0, 0, .1]), pick([0, 0, -.1]))


def f8():
    import unittest
    err = io.StringIO()
    s = unittest.defaultTestLoader.loadTestsFromName('test_the_chosen_angle_goes_the_short_way_around', g.PanelGuidance); print(unittest.TextTestRunner(stream=err).run(s))


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try: globals()['f'+n]()
    except Exception: traceback.print_exc()
from probe_kit import leave                                     # os._exit can crash at the very end on Windows
leave(0)
