"""End-to-end signal check for a stale surface with the same name."""
from workflow_cases import *
from PySide6.QtCore import QSettings
from GRIM_Backend.ui.app import GrimCutWindow
import logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

if __name__=='__main__':
    app=QApplication([])
    def wait(sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            app.processEvents()
            time.sleep(.02)
    with TemporaryDirectory(dir='.') as temp:
        d=Path(temp).resolve()
        q=GrimCutWindow(settings=QSettings(str(d/'test.ini'),QSettings.Format.IniFormat))
        q.show()
        q.main_tabs.setCurrentWidget(q.po_solver)
        wait(.5)
        w=q.po_solver.workspace
        mesh=d/'plate.stl'
        out=d/'saved.grim'
        plate(mesh)
        solve(**args(mesh,out))
        w.open_result(str(out))
        wait(.5)
        r=w.runs.current()
        print('before',stamp(mesh)==r.record['mesh_sha256'])
        plate(mesh,.60,.20)
        print('after',stamp(mesh)==r.record['mesh_sha256'])
        w.assembly_button.click()
        wait(2.)
        panel=q.feature_assembly_panel
        print('response, mesh, units, status',
              Path(panel.base_picker.path()).name, Path(panel.surface_picker.path()).name,
              panel.surface_units.currentData(),q.status.currentMessage())
        print('paired mesh is different',stamp(panel.surface_picker.path())!=r.record['mesh_sha256'])
        q.hide()
