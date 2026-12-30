"""Same nominal sector boundaries, two reasonable answers. Max power 100 m²
at 30° means 20 dBsm for closed [0,30], 0 dBsm for half-open [0,30).
Move the peak left by a degree and both must give 20 dBsm.
"""
import tempfile, logging, numpy as np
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
for i,angle in enumerate([30,29]):
    w.main_tabs.setCurrentIndex(0)
    grid=RcsGrid([0,angle,60],[0],[8],['VV'],rcs_power=np.array([1.,100.,1.]).reshape(3,1,1,1))
    key=w._add_dataset_row(grid,'Wing'+str(i),'synthetic')
    w.table.selectRow(i)
    app.processEvents()
    for widget in (w.list_pol,w.list_elev,w.list_freq,w.list_az):
        widget.selectAll()
    c=w.analysis_controls
    c.set_sector_settings(boxes=[dict(azimuth_band=(0,30),frequency_band=(8e9,8e9))],statistic='max')
    w._plot_sector_stats()
    plotting=next(line.get_ydata()[0] for line in w.plot_ax.lines if len(line.get_xdata())>1)
    w.main_tabs.setCurrentWidget(p)
    p.select_dataset_ids([key])
    p.set_plot_kind('sector_stats')
    box=p.sector_statistic_combo
    box.setCurrentIndex(box.findData('max'))
    p.sector_width_spin.setValue(30)
    assert p.build_preview()
    plot=p._preview_plan.slides[0].plots[0].plot
    print(angle,plotting,plot.title,plot.series[0].y,plot.note,p.axis_warning_label.text())
    assert np.isclose(plotting,20)
    assert np.isclose(plot.series[0].y[0],0 if angle==30 else 20)
