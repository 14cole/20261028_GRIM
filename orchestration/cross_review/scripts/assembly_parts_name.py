"""Assembly finding 5 in the tab: does it ask before the parts file of another vehicle is replaced?"""
import os, sys, warnings
from unittest import mock
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST')); warnings.simplefilter('ignore')
import numpy as np
import tests.test_assembly_grim as g
from tests.test_assembly_features import load, amplitude
from PySide6.QtWidgets import QMessageBox
t = g.PanelGuidance('setUp'); t.setUp(); p = t.panel; asked = []
t.body_and_mesh(); t.pick(p.line_csv_picker, t.dir/'lines.csv'); t.units(p.coordinate_units)
if any(not x.response for x in p.vehicle_parts() if x.kind == 'line'): t.drop('seam.grim')


def answer(*a, **k): asked.append([str(x)[:300] for x in a if isinstance(x, str)]); return QMessageBox.StandardButton.Yes


patches = [mock.patch.object(QMessageBox, n, side_effect=answer) for n in ('question', 'warning', 'information')] + [mock.patch.object(QMessageBox, 'exec', side_effect=lambda *a: asked.append(['a box of its own']) or QMessageBox.StandardButton.Yes)]
[x.start() for x in patches]; whole = {}
for out, leave in (('x_vehicle.grim', None), ('x.grim', 'top')):
    if leave:
        for m in ('set_instance_enabled', 'set_line_enabled'):
            if hasattr(p.model, m): print('has', m)
        values = p.model.values; import dataclasses; print([f.name for f in dataclasses.fields(values) if 'line' in f.name])
        g.write_lines(t.dir/'lines.csv', [["side", "seam", 1, -0.2, 0.1, -0.05, -0.2, 0.3, 0.05, -1, 0, 0, -1, 0, 0]]) if hasattr(g, 'write_lines') else __import__('tests.test_assembly_features', fromlist=['x']).write_lines(t.dir/'lines.csv', [["side", "seam", 1, -0.2, 0.1, -0.05, -0.2, 0.3, 0.05, -1, 0, 0, -1, 0, 0]])
        t.pick(p.line_csv_picker, t.dir/'lines.csv')
    p.output_picker.set_path(str(t.dir/out)); p.output_picker.editing_finished.emit(); t.wait(); asked.clear(); p.build_button.click(); t.wait()
    print(out, '| asked:', asked, '| status:', p.status_label.text()[:250], '| files', sorted(x.name for x in t.dir.glob('x*.grim'))); whole[out] = amplitude(load(t.dir/out)) if (t.dir/out).exists() else None
body, parts = amplitude(load(t.dir/'body.grim')), amplitude(load(t.dir/'x_parts.grim'))
print({k: None if v is None else float(abs(v-body-parts).max()) for k, v in whole.items()}); sys.stdout.flush(); os._exit(0)
