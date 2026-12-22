import sys,json
from pathlib import Path
import run
sys.path.insert(0,str(run.root.parent/'study'))
import physical
from fixtures import variant
from run import root,trial,np
import circle

def angular(case,arm):
    physical.study=root
    before=trial.specimen
    if case in ('weak','stack','ecc','loss'):trial.specimen=variant
    if arm=='integrated':
        import combined
        combined.install()
    if arm=='light':
        import memory,radial
        run.candidates.install('together')
        radial.install()
        memory.install('light')
    physical.bistatic(case,arm)

def series():
    rec=[]
    for key in ('cyl384','cyl768','extreme'):
        circle.eps[2]=400 if key=='extreme' else 100
        circle.k[:]=2*np.pi*1e9/299792458.*np.sqrt(circle.eps)
        a,b=circle.series(22),circle.series(35)
        d=root/'work'/key
        for tag in ['base','dense','rows']+(['guard'] if key=='extreme' else []):
            x=np.load(d/(tag+'.npy'),allow_pickle=False)
            assert trial.sha(x)==json.loads((d/(tag+'.json')).read_bytes())['fields']
            ratio=x/b
            rec.append(dict(key=key,arm=tag,series_change=float(abs(a/b-1).max()),
                relative=np.max(abs(ratio-1),axis=0).tolist(),db=float(abs(20*np.log10(abs(ratio))).max()),
                phase=float(abs(np.angle(ratio,deg=True)).max())))
    (root/'results'/'series.json').write_text(json.dumps(rec,indent=2)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='series':series()
    else:angular(*sys.argv[1:])
