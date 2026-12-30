"""Compare a measured distribution with warnings on its own inclusive range.
For 1 and 10 m² the levels are 0, 10 dBsm. No level is outside [0,10].
Changing the minimum to 1 should clip 1/2. A minimum of -1 includes both.
"""
import logging, tempfile, math
import numpy as np
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
tmp=tempfile.TemporaryDirectory()
w=GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini',QSettings.Format.IniFormat))
w.show()
app.processEvents()
p=w.ppt_workspace
key=w._add_dataset_row(RcsGrid([0,30],[0],[8],['VV'],rcs_power=np.array([1.,10.]).reshape(2,1,1,1)),'Bird','synthetic')
w.main_tabs.setCurrentWidget(p)
p.select_dataset_ids([key])
for box,key in ((p.plot_type_combo,'exceedance'),(p.x_scale_mode_combo,'fixed')):
    box.setCurrentIndex(box.findData(key))
p.x_step_spin.setValue(1)
for lo,hi in [(0,10),(1,10),(-1,11)]:
    p.x_min_spin.setValue(lo)
    p.x_max_spin.setValue(hi)
    assert p.build_preview()
    x=p._preview_plan.slides[0].plots[0].plot.series[0].x
    expected=sum(not lo<=10*math.log10(v)<=hi for v in [1,10])
    print(lo,hi,x,'outside',expected,'of 2',p.axis_warning_label.text())
    assert np.allclose(x[1:-1],[0,10])
