"""Run with the requirements installed. No display or GRIM preferences needed."""
from pathlib import Path
import csv, os, random, shutil, sys, tempfile, time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(root))
from PySide6.QtCore import Qt, QMimeData, QPointF, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication,QMessageBox
from GRIM_Backend.assembly import headless
service=headless.load_service()
from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
from GRIM_Backend.assembly.workspace import AssemblyWorkspace
from GRIM_Backend.assembly.part_dialogs import SolidDialog,LineDialog

def trial(d, seed, cycles, writer):
    rng=random.Random(seed)
    for ext in ('*.grim','*.stl','*.csv'):
        for path in (root/'GRIM_Backend/assembly/example').glob(ext):
            shutil.copy(path,d)
    def f(x): return str(d/x)
    w=AssemblyWorkspace()
    p=FeatureAssemblyPanel()
    w.set_feature_controls(p)
    p.set_service(service)
    p._draft_path=d/'drafts'/'trial.assembly.json'
    p.preview_ready.connect(w.load_feature_preview)
    p.preview_stale.connect(w.mark_preview_stale)
    p.comparison_ready.connect(w.response_comparison.set_outputs)
    w.resize(1250,900)
    w.show()
    errors=[]
    def fail(*args):
        errors.append(str(args[-1]))
    QMessageBox.question=lambda *a,**kw: QMessageBox.Yes
    QMessageBox.information=lambda *a,**kw: QMessageBox.Ok
    QMessageBox.warning=QMessageBox.critical=fail
    p._show_error=fail
    def confirm(dialog):
        dialog.show()
        dialog.accept()
        if dialog.isVisible(): fail(dialog.problem.text())
        dialog.hide()
    SolidDialog.exec=LineDialog.exec=confirm
    def wait(idle=False):
        limit=time.monotonic()+45
        for _ in range(3):
            app.processEvents()
            while p.job_is_running() or w.response_comparison._thread is not None or (idle and p._geometry_preview_timer.isActive()):
                assert time.monotonic()<limit, 'timeout'
                time.sleep(.002)
                app.processEvents()
        assert not errors, errors
    def pick(picker, name):
        picker.set_path(f(name))
        picker.editing_finished.emit()
        wait()
    def drop(*names):
        target=w.scene_canvas
        pos=target.rect().center()
        while not target.acceptDrops():
            pos=target.mapTo(target.parentWidget(),pos)
            target=target.parentWidget()
        mime=QMimeData()
        mime.setUrls([QUrl.fromLocalFile(f(n)) for n in names])
        args=(Qt.CopyAction|Qt.MoveAction,mime,Qt.LeftButton,Qt.ShiftModifier)
        for event in (QDragEnterEvent(pos,*args),QDropEvent(QPointF(pos),*args)):
            app.sendEvent(target,event)
            assert event.dropAction()==Qt.CopyAction and event.isAccepted()
        wait()
    wait()
    pick(p.base_picker,'rocket.grim')
    pick(p.surface_picker,'rocket.stl')
    pick(p.output_picker,'result.grim')
    p.add_copies(f('fastener.grim'),f('fastener.csv'))
    wait()
    drop('seam.csv','seam.grim')
    wait(True)
    recipe=d/'result.assembly.json'
    def parts():
        return [part.key for part in p.vehicle_parts() if part.kind in ('point','line')]
    assert len(parts())==2, parts()
    def select(key):
        p.show_part(*key)
        wait()
    def edit(action):
        key=rng.choice(parts())
        kind,name=key
        if action=='use':
            select(key)
            row=[row[0].key for row in p._shown_rows].index(key)
            item=p.parts_table.item(row,0)
            item.setCheckState(Qt.Unchecked if item.checkState()==Qt.Checked else Qt.Checked)
        elif action=='one':
            t=p.spatial_feature_tree
            item=rng.choice(list(t._instance_items.values()))
            toggle(item,2)
        elif action=='mirror':
            select(key)
            c=p.vehicle_feature_controls[kind]['mirror']
            if c.box.isChecked() and rng.random()<.45:
                c.box.click()
            else:
                if not c.box.isChecked(): c.box.click()
                c.axes[rng.choice('xz' if kind=='line' else 'xyz')].click()
        elif action=='folder':
            select(key)
            fs=[r[0].name for r in p._shown_rows if r[0].kind=='folder']
            if fs and rng.random()<.5: p._remove_folder(rng.choice(fs))
            elif fs and rng.random()<.6: p._move_marked(rng.choice(fs+[()]))
            else: p._add_folder(holding=True)
        elif action=='change_drop':
            file='fastener.csv'
            x=(d/file).read_text().splitlines()
            y=rng.choice((11,12,13))
            (d/file).write_text(x[0]+'\n'+'\n'.join(','.join([fields[0],fields[1],str(y),fields[3]]) for fields in (line.split(',') for line in x[1:]))+'\n')
            drop(file)
        elif action=='save':
            p.save_recipe_path(recipe)
        elif action=='reopen':
            p.save_recipe_path(recipe)
            p.load_recipe_path(recipe)
        elif action=='replace':
            select(key)
            p._remove_selected_part()
            wait()
            stem='fastener' if kind=='point' else 'seam'
            drop(stem+'.csv',stem+'.grim')
        elif action=='slant':
            select(next(key for key in parts() if key[0]=='line'))
            p._change_part_settings('line',slant_correction=rng.choice((True,False)))
        wait()
        assert len(parts())==2, parts()
    def toggle(item,column):
        item.setCheckState(column,Qt.Unchecked if item.checkState(column)==Qt.Checked else Qt.Checked)
    for i in range(cycles):
        actions=[]
        for _ in range(15):
            a=rng.choice('use one one mirror mirror folder change_drop save reopen replace slant'.split())
            actions.append(a)
            edit(a)
        wait(True)
        path=d/'result.grim'
        stamp=path.stat().st_mtime_ns if path.exists() else 0
        p.build_button.click()
        wait(True)
        assert path.exists() and stamp!=path.stat().st_mtime_ns, (p.status_label.text(),p.next_step_label.text())
        def outputs():
            arrays=[]
            for n in ['result.grim','result_parts.grim']:
                with np.load(f(n)) as x:
                    arrays.append({k:x[k] for k in ('frequencies','azimuths','elevations','polarizations','rcs_complex')})
            return arrays
        before=outputs()
        headless.run_recipe(recipe,acknowledge_warnings=True)
        after=outputs()
        vals=[]
        for a,b in zip(before,after):
            for k in a:
                if k!='rcs_complex': np.testing.assert_array_equal(a[k],b[k])
            vals.append(float(np.max(abs(a['rcs_complex']-b['rcs_complex']))))
        writer.writerow([seed,i,' '.join(actions),before[0]['rcs_complex'].size,*vals])
        print(seed,i,vals,flush=True)
        assert max(vals)==0
    w.close()
    w.deleteLater()
    app.processEvents()
if __name__=='__main__':
    app=QApplication([])
    with open(here/'builds.csv','w',newline='',buffering=1) as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['seed','cycle','actions','samples_per_output','whole_max_complex_difference','parts_max_complex_difference'])
        for seed in (32,33,34):
            with tempfile.TemporaryDirectory() as tmp:
                trial(Path(tmp),seed,6,writer)
