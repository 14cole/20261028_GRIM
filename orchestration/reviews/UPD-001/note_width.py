"""Does the statistics note fit its panel? Width of the drawn note against the PNG width (real 3x2 frame)."""
import sys,numpy as np,matplotlib
import logging; logging.getLogger('matplotlib.font_manager').disabled=True
from matplotlib.figure import Figure
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.statistics import build_statistical_specs as b
from GRIM_Backend.reports import report as r
from matplotlib import font_manager as fm
font=sys.argv[1] if len(sys.argv)>1 else None
if font:
    for f in sys.argv[1:]: fm.fontManager.addfont(f)
    for e in fm.fontManager.ttflist:
        if 'Liberation Sans'==e.name or 'Arimo'==e.name: object.__setattr__(e,'name','Arial')
az=np.arange(-180,181,1.); p=np.full((361,1,1,1),.01)*np.random.default_rng(1).random((361,1,1,1)); p[90]=0; p[100]=np.nan
s=b([('A',RcsGrid(az,[0.],[10.],['VV'],rcs_power=p,units=dict(azimuth='deg',elevation='deg',frequency='GHz')))],frequencies=[10.],elevation=0.,polarization='VV',kind='exceedance')[0]
f=r.azimuth_3x2_geometry().plot_frames[0]; o=Figure.savefig
def sv(fig,*a,**k):
    R=fig.canvas.get_renderer()
    for t in fig.texts: e=t.get_window_extent(R); print('note',repr(t.get_text()),'font',fm.findfont(t.get_fontproperties()).split('/')[-1],'right edge %.0f of %.0f px'%(e.x1,fig.bbox.width),'CLIPPED' if e.x1>fig.bbox.width else 'fits')
    return o(fig,*a,**k)
Figure.savefig=sv; import tempfile,os; r.render_plot_png(s,os.path.join(tempfile.mkdtemp(),'note.png'),width_points=f.width,height_points=f.height)
