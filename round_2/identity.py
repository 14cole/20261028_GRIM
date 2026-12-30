"""Two different default traces should have distinct keys in the exported image.
Test seventh overlay and control by dropping the seventh. The master legend is part
of the exported package. Five directions, one invalid cell: four valid looks.
"""
import tempfile,logging, json
from pathlib import Path
import numpy as np
from PIL import Image
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.report import export_report_images
logging.getLogger('matplotlib').setLevel(logging.ERROR)
work=tempfile.TemporaryDirectory()
root=Path(work.name)
w=GrimCutWindow(settings=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat))
w.show()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
def grid(v):
    return RcsGrid(np.arange(5)*10.,[0.],[8.],['VV'],rcs_power=np.array(v).reshape(5,1,1,1),units=dict(azimuth='deg',elevation='deg',frequency='GHz'))
for n in (6,7):
    ids=list('ABCDEFG')[:n]
    p.set_dataset_catalog([(k,k,grid([float(10**(i/10))]*5)) for i,k in enumerate(ids)])
    p.select_dataset_ids(ids)
    assert p.build_preview(),p.last_error
    s=p.preview_plan.slides[0]
    print('legend',[(e.label,e.color,e.line_style) for e in s.master_legend])
    dest=root/str(n)
    export_report_images(p.preview_plan,dest)
    for f in dest.rglob('*.png'):
        with Image.open(f) as img:
            row=np.array(img.convert('RGB'))
            count=(row==[31,95,153]).all(axis=2)
            along=count.sum(axis=1 if row.shape[0]>120 else 0)
            hits=np.where(along>(20 if row.shape[0]>120 else 1))[0]
            print(n,row.shape,[(int(g[0]),int(g[-1])) for g in np.split(hits,np.where(np.diff(hits)>1)[0]+1) if len(g)])
p.set_dataset_catalog([('X','X',grid([0.,1.,4.,100.,np.nan]))])
p.select_dataset_ids(['X'])
p.set_plot_kind('frequency')
c=p.frequency_azimuth_mode_combo
c.setCurrentIndex(c.findData('band'))
p.azimuth_percentile_spin.setValue(75)
assert p.build_preview(),p.last_error
q=p.preview_plan.slides[0].plots[0].plot
print(q.title,q.note,q.series[0].y,p.axis_warning_label.text())
from GRIM_Backend.reports.plot_data import build_frequency_spec
# Same issue within one series, no merging of datasets. Predicted ranks 3 and 4.
g=RcsGrid(np.arange(5)*10.,[0.],[8.,9.],['VV'],
    rcs_power=np.array([[0,0],[1,1],[4,4],[100,100],[np.nan,1000]])[:,None,:,None])
f=build_frequency_spec([('sample',g)],azimuth=None,azimuth_band=(0,40),azimuth_percentile=75,
       azimuth_interpolate=False,elevation=0,polarization='VV')
print(f.title,f.note,f.series[0].y)
assert np.allclose(f.series[0].y,10*np.log10([4,100])) and not np.allclose(f.series[0].y,[20,20])
