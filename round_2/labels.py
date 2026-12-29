"""Dataset text should render literally. PNG equality, then deliberate one-glyph change.
Run from clean parent with PYTHONPATH=grim. No PowerPoint."""
from pathlib import Path
from tempfile import TemporaryDirectory
from matplotlib import rc_context
from PIL import Image
from GRIM_Backend.reports import report as r
import logging
logging.getLogger("matplotlib").setLevel(logging.ERROR)
def render(name,shared,literal=False):
    with TemporaryDirectory() as tmp, rc_context({'text.parse_math':not literal}):
        path=Path(tmp)/'result.png'
        if shared:
            r.render_master_legend_png([r.LegendEntry(name,0)],path,width_points=840,height_points=26)
        else:
            s=r.PlotSeries((0.,1.),(0.,1.),name)
            plot=r.PlotSpec('probe','azimuth_rect','Test','deg','dBsm',(s,))
            r.render_plot_png(plot,path,width_points=280,height_points=175)
        with Image.open(path) as img:
            return img.tobytes()
for shared in [True,False]:
    for name in ('trial $5','_trial','cost $5 and $6','run $A_B$','cost $A__B$','run '+chr(92)+'$5','trial A','trial '+'W'*65+'A'):
        literal=render(name,shared,True)
        try:
            got=render(name,shared)
            print(shared,repr(name),'literal',got==literal,'distinguishable suffix',got!=render(name+'B',shared))
            if name=='trial A':
                assert got==literal and got!=render('trial B',shared)
        except ValueError as e:
            print(shared,repr(name),'exception',str(e)[-120:])
