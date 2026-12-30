"""v1.py: a vehicle whose placement CSV has a space after each comma, or a line with only a space at its end: does Build vehicle work?"""
import os, sys, time, shutil
from pathlib import Path
import numpy as np
from rv import tree
import GRIM_Backend
sys.path.insert(0, os.path.join(list(GRIM_Backend.__path__)[0], 'tests'))
import test_assembly_grim as T
from unittest import mock


class Case(T.PanelGuidance):
    def runTest(self): pass


for how in ('as GRIM writes it', 'a space after each comma', 'a last line with one space', 'an empty line in the middle'):
    t = Case(); t.setUp()
    try:
        panel = t.panel; shown = []; panel._show_error = lambda exc: shown.append(f'{type(exc).__name__}: {exc}')
        t.with_parts(); t.pick(panel.output_picker, t.dir / 'result.grim'); panel.save_recipe_path(t.dir / 'car.assembly.json'); t.wait()
        csv = Path(panel.model.values.line_locations_csv); text = csv.read_text()
        rows = text.strip().splitlines()
        if how.startswith('a space'): text = '\n'.join([rows[0]] + [r.replace(',', ', ') for r in rows[1:]]) + '\n'
        if how.startswith('a last'): text = '\n'.join(rows) + '\n \n'
        if how.startswith('an empty'): text = '\n'.join(rows[:1] + [''] + rows[1:]) + '\n'
        csv.write_text(text); panel._recipe_dirty = False
        with mock.patch.object(T.QMessageBox, 'question', return_value=T.QMessageBox.StandardButton.Yes), mock.patch.object(T.QMessageBox, 'warning', return_value=T.QMessageBox.StandardButton.Yes):
            panel.load_recipe_path(t.dir / 'car.assembly.json'); t.wait()
            ready = panel.build_button.isEnabled(); (t.dir / 'result.grim').unlink(missing_ok=True); panel.build_button.click(); t.wait()
        print(tree(), how, '| button enabled:', ready, '| result written:', (t.dir / 'result.grim').exists(), '| errors shown:', shown[:3], flush=True)
    except Exception as e: print(tree(), how, 'script stopped:', type(e).__name__, str(e)[:300], flush=True)
    try: t.doCleanups()
    except Exception as e: print('   cleanup', type(e).__name__, str(e)[:120])
sys.stdout.flush(); os._exit(0)
