"""Around the corrections of the PO Solver tab: po_more.py NAME..."""
import os, sys, time, traceback
from pathlib import Path
from unittest import mock
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_po_solver as t
from tests.test_po_solver import *          # noqa


class F(t.PoSolver):
    def runTest(self): pass

    def meanwhile(self, there, mesh=None):
        """Solve, while another program saves a file under the name of the result."""
        page, solve = self.page, mesh_estimate.estimate_body_from_mesh
        def beside(*m, **k): Path(there).write_text('precious'); return solve(*m, **k)
        with mock.patch.object(mesh_estimate, 'estimate_body_from_mesh', beside), self.answer(QMessageBox.StandardButton.Yes) as asked:
            page.solve_button.click(); self.until(lambda: not page.job_is_running())
        kept = Path(there).read_bytes()[:8] == b'precious'
        print('   asked', asked.call_count, '| the other file is', 'kept' if kept else 'REPLACED WITHOUT A QUESTION', '| result', page.result, '|', page.error.text()[:120], flush=True)

    def paths(self):
        page = self.page; (self.dir/'other').mkdir(); (self.dir/'sub').mkdir()
        for typed, there in (('plain', self.dir/'plain.grim'), ('../'+self.dir.name+'/up', self.dir/'up.grim'), ('sub/../over', self.dir/'over.grim'), ('sub/in', self.dir/'sub'/'in.grim'),
                             (str(self.dir/'other'/'full'), self.dir/'other'/'full.grim'), ('./dot', self.dir/'dot.grim')):
            self.enter(); page.output.edit.setText(typed); page.output.edit.textEdited.emit(typed)
            print('typed', typed, '->', page.output.path()); self.meanwhile(there)
        os.chdir(self.dir); link = self.dir/'link'; link.symlink_to(self.dir/'other', target_is_directory=True)
        self.enter(); page.output.edit.setText('link/x'); page.output.edit.textEdited.emit('link/x'); print('through a link'); self.meanwhile(self.dir/'other'/'x.grim')

    def relative(self):
        """The mesh typed with its name alone, from the folder that it is in."""
        page = self.page; os.chdir(self.dir); self.enter()
        for name in ('edit', 'path_edit', 'line_edit'):
            if hasattr(page.mesh, name): print('mesh has', name)
        print('mesh path', page.mesh.path(), '| result', page.output.path())
        try: page.mesh.set_path('box.stl')
        except Exception as e: print(type(e).__name__, e)
        self.until(lambda: not page._reading()); print('mesh path', page.mesh.path(), '| result', page.output.path())
        self.meanwhile(self.dir/Path(page.output.path()).name)

    def widths(self):
        """Do the boxes of the bounces row and of the cut show their whole text with more decimals?"""
        page = self.page; self.enter(azimuths='0, 90, 270.1002, 359.123456', elevations='-12.123456, 0'); self.solve(); page.show(); page.resize(1280, 800); row = page.bounce_row
        for look in ((0., 0.), (-179.5, -12.5), (350., 75.04), (-359.123456, -89.123456)):
            row.set_look(look); self.app.processEvents()
            for name, box in (('azimuth', row.azimuth), ('elevation', row.elevation)):
                line = box.lineEdit(); need = line.fontMetrics().horizontalAdvance(line.text()); have = line.contentsRect().width() - 4
                print(f'   {name} {line.text()!r}: needs {need}, has {have}', '' if have >= need else 'CUT', flush=True)
        plot = page.plot
        for along in range(plot.along.count()):
            plot.along.setCurrentIndex(along); self.app.processEvents()
            for key, (label, choice) in plot.at.items():
                if not choice.isVisible(): continue
                for i in range(choice.count()):
                    choice.setCurrentIndex(i); self.app.processEvents()
                    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
                    o = QStyleOptionComboBox(); choice.initStyleOption(o); have = choice.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, o, QStyle.SubControl.SC_ComboBoxEditField, choice).width()
                    need = choice.fontMetrics().horizontalAdvance(choice.currentText()); print(f'   along {plot.along.currentText()}, {key} {choice.currentText()!r}: needs {need}, has {have}', '' if have >= need else 'CUT', flush=True)

    def again(self):
        """A result that is replaced by a run of this window, by another one, and both at once."""
        page, runs = self.page, self.page.runs; self.enter(); self.solve(); first = Path(page.result)
        shown = lambda: [(r.name, np.round(l, 2).tolist()[:3]) for r, n, s, l in page.plot.curves()[0]]
        print('first', shown(), [r.name for r in runs.runs])
        page.output.set_path(str(first)); enter_samples(page.axes['frequencies_ghz'], '4')
        with self.answer(QMessageBox.StandardButton.Yes) as asked: self.solve()
        print('replaced by this window: asked', asked.call_count, shown(), [r.name for r in runs.runs], '| error', page.error.text() if page.error.isVisible() else None)
        # another window solves the same name while a run of this window goes on with it
        page.output.set_path(str(first)); enter_samples(page.axes['frequencies_ghz'], '5'); solve = mesh_estimate.estimate_body_from_mesh
        def beside(*m, **k):
            solve(str(self.dir/'box.stl'), units='meters', frequencies_ghz=[6.], azimuths_deg=np.arange(0., 360., 30.), elevations_deg=[0.], output_grim=str(first)); return solve(*m, **k)
        with mock.patch.object(mesh_estimate, 'estimate_body_from_mesh', beside), self.answer(QMessageBox.StandardButton.Yes) as asked:
            page.solve_button.click(); self.until(lambda: not page.job_is_running())
        print('both at once: asked', asked.call_count, [(r.name, r.state, r.samples.get('frequencies')) for r in runs.runs], shown(), '|', page.error.text())
        self.app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        print('after coming back', [(r.name, r.samples.get('frequencies')) for r in runs.runs], shown(), '|', page.error.text())


for name in sys.argv[1:]:
    case = F(); case.setUp(); print('---', name, flush=True)
    try: getattr(case, name)()
    except Exception: traceback.print_exc()
    finally: case.doCleanups()
sys.stdout.flush(); os._exit(0)
