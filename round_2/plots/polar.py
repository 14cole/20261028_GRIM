"""Can the renderer keep an in-range peak between two clipped samples?
Five 5° points. A 0 dB peak at 0° within [-20,10] must leave trace ink
two thirds of the way from center to north. Lower both neighbours from
-19 to -21 dB. Only the neighbours should leave the plotting area.
"""
import logging,tempfile,json
from pathlib import Path
import numpy as np
from PIL import Image
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.report import export_report_images
from matplotlib.figure import Figure
tmp=tempfile.TemporaryDirectory()
w=GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini',QSettings.Format.IniFormat))
w.show()
app.processEvents()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
p.legend_mode_combo.setCurrentIndex(p.legend_mode_combo.findData('none'))
save=Figure.savefig
boxes=[]
def record(fig,*a,**kw):
    r=save(fig,*a,**kw)
    ax=fig.axes[0]
    boxes.append((ax.bbox.bounds,ax.get_xlim(),ax.get_ylim()))
    return r
Figure.savefig=record
for peak,side in [(0,-19),(0,-21),(-10,-21),(0,-90),(-5,-90)]:
    auto=side==-90
    levels=[-10,side,peak,side,-10] if auto else [side,side,peak,side,side]
    grid=RcsGrid([-10,-5,0,5,10],[0],[8],['VV'],rcs_power=10**(np.array(levels)[:,None,None,None]/10))
    key=w._add_dataset_row(grid,str(side)+' '+str(peak),'synthetic')
    p.select_dataset_ids([key])
    for kind in ('azimuth_polar','azimuth_rect'):
        p.set_plot_kind(kind)
        p.scale_mode_combo.setCurrentIndex(p.scale_mode_combo.findData('shared_auto' if auto else 'fixed'))
        p.y_min_spin.setValue(-20)
        p.y_max_spin.setValue(10)
        p.y_step_spin.setValue(10)
        assert p.build_preview()
        plan=p._preview_plan
        path=Path(tempfile.mkdtemp(dir=tmp.name))/'assets'
        export_report_images(plan,path)
        png=next(path.rglob('*.png'))
        img=Image.open(png).convert('RGB')
        rgb=np.asarray(img).astype(int)
        blue=np.max(np.abs(rgb-[31,95,153]),axis=2)<28
        (l,b,width,height),xr,yr=boxes[-1]
        x=round(l+width/2)
        y=round(rgb.shape[0]-b-height*((.5 if kind=='azimuth_polar' else 0)+(peak-yr[0])/(yr[1]-yr[0])*(.5 if kind=='azimuth_polar' else 1)))
        print(kind,peak,side,yr,x,y,'all blue',blue.sum(),'at peak',blue[y-5:y+6,x-5:x+6].sum(),p.axis_warning_label.text())
        img.save(f'{kind}{peak}_{side}.png')
