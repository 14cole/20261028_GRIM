"""B3. Invert coordinates from saved PNGs. Use the saved axes rectangle
and limits as a ruler only. Do not read plotted artists or series values.
Use a disposable current directory, dependencies as in GRIM.
"""
import logging, tempfile, json, itertools
from pathlib import Path
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.report import export_report_images
tmp=tempfile.TemporaryDirectory()
w=GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini',QSettings.Format.IniFormat))
w.show()
app.processEvents()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
p.legend_mode_combo.setCurrentIndex(p.legend_mode_combo.findData('none'))
save=Figure.savefig
rulers=[]
def record(fig,*a,**kw):
    result=save(fig,*a,**kw)
    ax=fig.axes[0]
    rulers.append((ax.bbox.bounds,ax.get_xlim(),ax.get_ylim()))
    return result
Figure.savefig=record
az=np.arange(0,360,30)
el=np.linspace(-10,10,9)
freq=np.linspace(8,11,7)
# Repeated levels and intentional zigzags. Work in SI and convert to native units.
db=np.array([0,3,8,9,8,3,0,-4,-9,-7,-4,-1])[:,None,None]+np.linspace(0,7,len(el))[None,:,None]+np.arange(len(freq))[None,None,:]
def predictions(unit):
    truth=db+(10*np.log10(2*np.pi*freq*1e9/299792458) if unit=='dBke' else 0)
    v=truth[:,0,0]
    levels=np.unique(v)
    mid=(levels[:-1]+levels[1:])/2
    return dict(azimuth_rect=(az,v,(-10,340,50)),azimuth_polar=(az,v,(0,360,45)),
                elevation=(el,truth[0,:,0],(-12,12,4)),frequency=(freq,truth[0,0,:],(7,12,1)),
                exceedance=(mid,np.array([100*np.mean(v>=t) for t in mid]),(-20,40,10)),
                sector_stats=(np.arange(30,360,60),10*np.log10(np.mean(10**(v.reshape(6,2)/10),axis=1)),(-10,350,60)))
def recover(path,kind,x,y):
    rgb=np.asarray(Image.open(path).convert('RGB')).astype(int)
    rows,cols=np.where(np.max(np.abs(rgb-[31,95,153]),axis=2)<28)
    (l,b,width,height),(xmin,xmax),(ymin,ymax)=rulers.pop()
    xx,yy=cols+.5-l,rgb.shape[0]-rows-.5-b
    if kind=='azimuth_polar':
        dist=np.hypot(xx-width/2,yy-height/2)
        angle=np.arctan2(xx-width/2,yy-height/2)
        theta=np.radians(x)
        # Distance to each expected point in pixels. Invert nearest pixel.
        ex=width/2*(1+np.sin(theta)*(y-ymin)/(ymax-ymin))
        ey=height/2*(1+np.cos(theta)*(y-ymin)/(ymax-ymin))
        errors=np.hypot(xx[:,None]-ex,yy[:,None]-ey)
        got=ymin+2*dist[errors.argmin(axis=0)]/height*(ymax-ymin)
        scale=height/2
    else:
        ex=width*(x-xmin)/(xmax-xmin)
        ey=height*(y-ymin)/(ymax-ymin)
        errors=np.hypot(xx[:,None]-ex,yy[:,None]-ey)
        got=ymin+yy[errors.argmin(axis=0)]/height*(ymax-ymin)
        scale=height
    offset=np.min(errors,axis=0)
    # Shift predictions 10% of scale. At least one shifted point must miss.
    if kind=='azimuth_polar':
        ex+=.1*scale*np.sin(theta)
        ey+=.1*scale*np.cos(theta)
    else:
        ey+=.1*scale
    spoiled=np.min(np.hypot(xx[:,None]-ex,yy[:,None]-ey),axis=0)
    if max(offset)>2.5 or max(spoiled)<=2.5:
        print('FAIL',ctx,offset,spoiled,y,got)
    return max(offset),max(abs(y-got)),max(spoiled)
def choose(box,key):
    assert box.findData(key)>=0
    box.setCurrentIndex(box.findData(key))
summary={}
for unit,angle,(fu,scale) in itertools.product(['dBsm','dBke','dB'],['deg','rad'],[('GHz',1),('MHz',1e3),('kHz',1e6),('Hz',1e9)]):
    expected=predictions(unit)
    ang=np.deg2rad if angle=='rad' else np.asarray
    grid=RcsGrid(ang(az),ang(el),freq*scale,['VV'],rcs_power=10**(db[...,None]/10),
                 units=dict(azimuth=angle,elevation=angle,frequency=fu,rcs_log_unit=unit))
    key=w._add_dataset_row(grid,unit+angle+fu,'synthetic')
    p.select_dataset_ids([key])
    p.select_frequencies([freq[0]*scale])
    p.azimuth_combo.setCurrentIndex(0)
    p.elevation_combo.setCurrentIndex(0)
    p.sector_width_spin.setValue(60)
    for kind,(x,y,(lo,hi,step)) in expected.items():
        p.set_plot_kind(kind)
        for fx,fy in itertools.product([False,True],repeat=2):
            if fy and kind=='exceedance':
                continue
            ctx=(unit,angle,fu,kind,fx,fy)
            choose(p.x_scale_mode_combo,'fixed' if fx else 'automatic')
            choose(p.scale_mode_combo,'fixed' if fy else 'shared_auto')
            p.x_min_spin.setValue(lo)
            p.x_max_spin.setValue(hi)
            p.x_step_spin.setValue(step)
            p.y_min_spin.setValue(-20)
            p.y_max_spin.setValue(40)
            p.y_step_spin.setValue(10)
            plan=p._build_plan()
            with tempfile.TemporaryDirectory() as scratch:
                path=Path(scratch)/'assets'
                rulers.clear()
                export_report_images(plan,path)
                rec=json.loads((path/'manifest.json').read_text())['slides'][0]['plots'][0]
                assert rec['type']==kind
                assert rec['units']['x' if kind=='exceedance' else 'y']==unit
                px,res,bad=recover(path/rec['relative_path'],kind,x,y)
                summary.setdefault(kind,[]).append((px,res,bad,len(y)))
    print('complete',unit,angle,fu)
for kind,vals in summary.items():
    px,res,bad,n=np.array(vals).T
    print(kind,len(px),n.sum(),'max px',max(px),'max level error',max(res),'min spoiled max',min(bad))
    assert max(px)<=2.5<min(bad)
