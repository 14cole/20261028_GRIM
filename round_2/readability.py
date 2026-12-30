"""C3. White background, minimum WCAG proxy ratios of 3 graphic and 4.5 text.
Read colors from PNG, sizes from artists at export. Machado full-severity
simulations are screens, not reader studies or print proofs. Needs colorspacious.
"""
import tempfile,logging,itertools,math
from pathlib import Path
from unittest.mock import patch
import numpy as np
from matplotlib.figure import Figure
from matplotlib.text import Text
from PIL import Image
from colorspacious import cspace_convert
from GRIM_Backend.reports import report as r
logging.getLogger('matplotlib').setLevel(logging.ERROR)
def Y(rgb):
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)@[.2126,.7152,.0722]
def contrast(rgb):
    return 1.05/(Y(rgb)+.05)
assert abs(contrast(np.zeros(3))-21)<1e-6 and contrast(np.ones(3))<3
save=Figure.savefig
def observe(fig,*args,**kwargs):
    print('text pt',sorted({t.get_fontsize() for t in fig.findobj(Text) if t.get_text() and t.get_visible()}))
    return save(fig,*args,**kwargs)
def render(n):
    s=tuple(r.PlotSeries((0.,1.),(i+1.,i+1.),'Series '+str(i+1)) for i in range(n))
    spec=r.PlotSpec('a','azimuth_rect','Cross section','Azimuth (deg)','RCS (dBsm)',s,(0,1),(0,n+1),note='Equal samples',show_legend=False)
    with tempfile.TemporaryDirectory() as td,patch.object(Figure,'savefig',observe):
        p=Path(td)/'a.png'
        box=r.azimuth_3x2_geometry().plot_frames[0]
        r.render_plot_png(spec,p,width_points=box.width,height_points=box.height)
        with Image.open(p) as im:
            row=np.array(im.convert('RGB'))[:,im.width//2,:]
    return row
row=render(7)
rgb=np.array([list(bytes.fromhex(c[1:])) for c in r.PlotRenderStyle().default_colors])
places=[]
for c in rgb:
    ids=np.where((row==c).all(axis=1))[0]
    assert len(ids)>0
    places.append(ids)
    print(c,ids,round(contrast(c/255),2),round(float(c/255@[.299,.587,.114])*255))
assert np.max(np.diff(places[0]))>30
assert np.sum((render(6)==rgb[0]).all(axis=1))<len(places[0])
colors=rgb/255
print('neutral luminance equivalents',np.round((1.055*Y(colors)**(1/2.4)-.055)*255))
for kind in ('deuteranomaly','protanomaly','tritanomaly'):
    sim=np.clip(cspace_convert(colors,dict(name='sRGB1+CVD',cvd_type=kind,severity=100),'sRGB1'),0,1)
    lab=cspace_convert(sim,'sRGB1','CIELab')
    print(kind,min((np.linalg.norm(lab[i]-lab[j]),i+1,j+1) for i,j in itertools.combinations(range(6),2)))
print('text ratio',contrast(np.array([23,32,51])/255))
for pt in (6,7.5,8.5,10,18):
    print(pt,'pt em height in pixels at 1080p',pt*2,'arcmin at 6 screen heights',math.degrees(math.atan(pt/540/6))*60)
