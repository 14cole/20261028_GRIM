"""D4 synthetic comparisons. Use the isolated Python, current directory containing grim.
No Office. Predictions before measuring: a deep isolated null will dominate full
range. A 30-degree maximum should move bins on removing the first look under a
first-look origin. Doubling density should double dimensions, not source detail.
Saving just source tags cannot recover changed numbers. The path count in SVG
must be positive, and an array round-trip must reject one changed dB sample.
"""
import os,sys,tempfile,io,time,logging,json,zlib
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path("grim").resolve()))
work=tempfile.TemporaryDirectory(dir=Path.cwd())
os.environ.update(MPLCONFIGDIR=work.name,XDG_CACHE_HOME=work.name,MPLBACKEND="Agg",
                  QT_QPA_PLATFORM="offscreen",XDG_CONFIG_HOME=work.name)
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import NamedGrid
from GRIM_Backend.reports.statistics import build_statistical_specs
from GRIM_Backend.reports.workspace import _finite_common_y_limits
from GRIM_Backend.reports.report import PlotSeries,PlotSpec,azimuth_3x2_geometry,render_plot_png
def spec(x,y):
    return PlotSpec("test","azimuth_rect","Synthetic response","Azimuth (deg)","dBsm",
                    tuple(PlotSeries.from_values(x,yy,label=f"C{i}") for i,yy in enumerate(y)))
x=np.arange(360)
for low in (-260.,-80.,-59.):
    y=np.zeros(360)
    y[0],y[180],y[181]=low,-10.,10.
    lo,hi=_finite_common_y_limits([spec(x,[y])])
    print("injected low",low,"automatic",lo,hi,"hidden",sum(y<lo),
          "fraction of span occupied by core",20/(hi-lo),"vs full data",20/(10-low))
    assert bool(sum(y<lo))==(low<-60)
for start in [0,1]:
    az=np.arange(start,360,dtype=float)
    db=np.where(az==30,20.,-20.)
    g=RcsGrid(az,[0],[10],["VV"],rcs_power=(10**(db/10))[:,None,None,None],
              units={"azimuth":"deg","frequency":"GHz","elevation":"deg"})
    item=build_statistical_specs([NamedGrid("C",g)],frequencies=[10],elevation=0,
                                polarization="VV",kind="sector_stats",statistic="max",
                                sector_width_deg=30)[0].series[0]
    peaks=[max(db[(az>=l)&(az<l+30)]) for l in (start,start+30)]
    fixed=[max(db[(az>=l)&(az<l+30)]) for l in (0,30)]
    print("first look",start,"first two peaks",peaks,"fixed",fixed)
    assert np.allclose(item.y[:6:3],peaks)
    assert (fixed!=peaks)==bool(start)
rng=np.random.default_rng(2027)
az=np.arange(36000)*.01
# Synthetic aspect samples, distinct ripples, 0.35 dB rms variation.
db=np.stack([-12+9*np.cos(np.radians(az*2+i))+3*np.sin(np.radians(az*25+i))+
             rng.normal(0,.35,len(az)) for i in range(8)])
mem=io.BytesIO()
np.savez_compressed(mem,x=az,y=db)
print("shared x and 8 y raw",az.nbytes+db.nbytes,"compressed",len(mem.getvalue()),
      "JSON compressed",len(zlib.compress(json.dumps([az.tolist(),db.tolist()]).encode())))
mem.seek(0)
with np.load(mem,allow_pickle=False) as v:
    assert np.array_equal(v['x'],az) and np.array_equal(v['y'],db)
    wrong=db.copy()
    wrong[0,0]+=.01
    assert not np.array_equal(v['y'],wrong)
frame=azimuth_3x2_geometry().plot_frames[0]
save=Figure.savefig
def measure(n,fmt,dpi):
    chart=spec(az[::n],db[:,::n])
    dst=Path(work.name)/("chart."+fmt)
    def write(fig,path,**opts):
        opts["format"]=fmt
        return save(fig,path,**opts)
    start=time.process_time()
    with patch.object(Figure,'savefig',write):
        render_plot_png(chart,dst,width_points=frame.width,height_points=frame.height,dpi=dpi)
    elapsed=time.process_time()-start
    if fmt=="png":
        with Image.open(dst) as im:
            dim=im.size
            assert abs(dim[0]-frame.width*dpi/72)<1
            im.verify()
    else:
        raw=dst.read_bytes()
        assert b"<path " in raw and b"<image " not in raw
        dim="vector"
    print(len(az[::n]),fmt,dpi,dim,dst.stat().st_size,round(elapsed,3),"CPU s")
measure(100,"png",160) # warm-up
for n in (100,1):
    for fmt,dpi in [("png",160),("png",320),("svg",160)]:
        measure(n,fmt,dpi)
