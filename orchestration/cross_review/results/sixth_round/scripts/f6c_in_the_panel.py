"""f6c_in_the_panel.py [ROUNDING]: the two files of a joint are dropped together on the real Vehicle panel, then Build vehicle.

The body has its own mesh and was solved without the joint. The result should be body + (file with the joint - file without it).
ROUNDING of the profile points: 3 = 0.1 mm (default), 2 = 0.001 in, 0 = exact.
"""
import os, shutil, sys
own = sys.argv[1:]; sys.argv = sys.argv[:1]
import numpy as np
from unittest import mock
from rv import tree
import GRIM_Backend
sys.path.insert(0, os.path.join(list(GRIM_Backend.__path__)[0], 'tests'))
import test_assembly_features as F
import test_assembly_grim as T
IN = 0.0254
source = open('f6_rounded_profiles.py').read().split("t = Case()")[0]
names = {}; exec(compile(source, 'f6_rounded_profiles.py', 'exec'), names); draw = names['draw']
name, unit, digits = [('exact', 1., None), ('0.0001 in', IN, 4), ('0.001 in', IN, 3), ('0.1 mm', 1., 4), ('0.01 mm', 1., 5)][int(own[0]) if own else 3]


class Case(T.PanelGuidance):
    def runTest(self): pass


r = np.random.default_rng(3)
for case in range(int(own[1]) if len(own) > 1 else 4):
    L = r.uniform(1., 4.); shape = (L, L * r.uniform(.04, .08), L * r.uniform(.2, .35), L * r.uniform(.08, .15), L * .03)
    joint = (L * r.uniform(.45, .7), 0.5 * IN, 0.2 * IN); a, b, c = (int(r.integers(60, 120)) for _ in range(3))
    t = Case(); t.setUp(); panel = t.panel; shown, asked = [], []; panel._show_error = lambda exc: shown.append(f'{type(exc).__name__}: {exc}')
    try:
        make = names['Case'](); make.setUp()
        make.round('clean.grim', draw(shape, a, None, unit, digits)); make.round('joint.grim', draw(shape, b, joint, unit, digits), 0.02)
        F.write_stl(make.dir / 'own.stl', F.revolved([tuple(p) for p in draw(shape, 90, None, 1., None)]) @ F.CAD2AXIS); make.body('other.grim', make.AZIMUTHS)
        for each in ('clean.grim', 'joint.grim', 'own.stl', 'other.grim'): shutil.copy(make.dir / each, t.dir / each)
        make.doCleanups()
        t.pick(panel.base_picker, t.dir / 'other.grim'); t.pick(panel.surface_picker, t.dir / 'own.stl'); t.units(panel.surface_units); t.wait()
        t.drop('clean.grim', 'joint.grim'); t.wait(); ring = panel.model.values.rings[0]
        t.pick(panel.output_picker, t.dir / 'result.grim'); t.wait()
        def answer(*args, **_): asked.append(' '.join(str(v) for v in args if isinstance(v, str))); return T.QMessageBox.StandardButton.Yes
        with mock.patch.object(T.QMessageBox, 'question', side_effect=answer), mock.patch.object(T.QMessageBox, 'warning', side_effect=answer):
            ready = panel.build_button.isEnabled(); step = t.next_step; panel.build_button.click(); t.wait()
        out = t.dir / 'result.grim'; text = f'taken as with the gap: {os.path.basename(ring["with_gap"])}; without: {os.path.basename(ring["without_gap"])}; '
        if out.exists():
            got, body, one, two = (F.amplitude(F.load(t.dir / n)) for n in ('result.grim', 'other.grim', 'joint.grim', 'clean.grim')); true = body + one - two
            db = lambda v: 10 * np.log10(np.maximum(abs(v) ** 2, 1e-30)); ok = (abs(true) > 1e-3 * abs(true).max()) & (abs(got) > 1e-9)
            text += f'result written; joint = {"minus " if abs(got - body + one - two).max() < 1e-6 * abs(one - two).max() else "plus " if abs(got - true).max() < 1e-6 * abs(one - two).max() else "not "}(with - without); level off by up to {abs(db(got) - db(true))[ok].max():.1f} dB'
        else: text += 'no result'
        print(f'{tree()} profiles with {name}, vehicle {case} ({L:.2f} m): button enabled {ready}; {text}', flush=True)
        for v in asked[:2]: print('      asked:', v[:400].replace('\n', ' '))
        for v in shown[:2]: print('      error:', v[:300])
        from PySide6.QtWidgets import QWidget
        told = {}
        for root in (panel, t.workspace):
            for w in [root, *root.findChildren(QWidget)]:
                for get in ('text', 'toPlainText', 'toolTip'):
                    try: v = getattr(w, get)()
                    except Exception: continue
                    if isinstance(v, str) and 'already in the shape' in v: told.setdefault((type(w).__name__, w.objectName(), get, w.isVisibleTo(root)), v)
        print('      the words "already in the shape" stand in:', {k: v[max(0, v.find('already in the shape') - 40):][:210].replace(chr(10), ' ') for k, v in told.items()} or 'no text of the window', '| after the build it says:', t.next_step[:120].replace(chr(10), ' '), '|', panel.status_label.text()[:300].replace(chr(10), ' '))
        if not out.exists(): print('      next step:', step[:200], '| status:', panel.status_label.text()[:300])
    except Exception as e: import traceback; print(tree(), case, 'script stopped:', type(e).__name__, str(e)[:300], traceback.format_exc()[-500:], flush=True)
    try: t.doCleanups()
    except Exception as e: print('   cleanup', type(e).__name__, str(e)[:120])
sys.stdout.flush(); os._exit(0)
