"""Compare the submitted renderer against literal text on the earlier revision.
Use an absolute path for each checkout. Disable project imports from PYTHONPATH.
The PNG pixels must match. Every one-letter alteration must change the pixels.
Usage: python legend_check.py BEFORE AFTER
"""
from pathlib import Path
import sys,os,subprocess
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
if sys.argv[1]!='worker':
    def collect(root,mode):
        p=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'worker',
                         str(Path(root).resolve()),mode],check=True,text=True,
                         capture_output=True,env=dict(os.environ,PYTHONPATH=''))
        return json.loads(p.stdout)
    expected=collect(sys.argv[1],'literal')
    before=collect(sys.argv[1],'normal')
    after=collect(sys.argv[2],'normal')
    mismatch=lambda out: [k for k in expected if expected[k]!=out[k]]
    print('differences from literal, before',mismatch(before),'after',mismatch(after))
    assert mismatch(before) and not mismatch(after)
    assert all(a!=b for a,b in after.values())
    print(len(after),'matched and changed suffix distinguished')
    sys.exit(0)
sys.path.insert(0,sys.argv[2])
from GRIM_Backend.reports import report as r
from PIL import Image
from matplotlib import rc_context
def pixels(name,shared):
    with TemporaryDirectory() as td, rc_context({'text.parse_math':sys.argv[3]=='normal'}):
        file=Path(td)/'test.png'
        try:
            if shared:
                r.render_master_legend_png([r.LegendEntry(name,0)],file,width_points=840,height_points=26)
            else:
                series=r.PlotSeries((0.,1.),(0.,1.),name)
                plot=r.PlotSpec('probe','azimuth_rect','Test','deg','dBsm',(series,))
                r.render_plot_png(plot,file,width_points=280,height_points=175)
        except ValueError:
            return None
        with Image.open(file) as image:
            return sha256(image.tobytes()).hexdigest()
names=['trial $5','_trial','cost $5 and $6','run $A_B$','cost $A__B$','run '+chr(92)+'$5','trial A','trial '+'W'*65+'A']
print(json.dumps({str((shared,i)): [pixels(n,shared),pixels(n+'B',shared)]
                  for i,n in enumerate(names) for shared in (True,False)}))
