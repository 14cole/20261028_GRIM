"""Driver for a single paired run. Original G2D-0051 library and timings. Independent of shared worktrees."""
import os,sys,json,time,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
kit=here.parent/'pilot'
sys.path.insert(0,str(kit))
import trial,probe,cases
from shapes import geometry
import numpy as np
keys=['shield15','magnetic','skew3750','cards']
def shape(key):
    if key=='skew3750':
        return probe.sketch(3750),str(trial.G),'meters',3.,1
    if key=='shield15':
        scene,path,u,f,_,n=cases.make(trial.G,key)
        return scene,path,u,f,n
    label,scale,ghz={'magnetic':('magnet',20.1,8.2),'cards':('strips',26.5,16.0)}[key]
    scene,path,u=geometry(trial.G,label)
    for seg in scene['segments']:
        seg['properties'][1]=str(round(int(seg['properties'][1])*scale))
        for pt in seg['point_pairs']:
            for i in ('1','2'):
                x,y=pt['x'+i],pt['y'+i]
                pt['x'+i]=.94*x-.17*y+.007*float(np.sin(17*y))
                pt['y'+i]=.16*x+1.12*y+.009*float(np.cos(9*x))
    return scene,path,u,ghz,1

def run(key,method,tag):
    assert key in keys and method in ('base','radial')
    if method=='radial':
        import radial
        radial.install()
    where=here/'work'/key
    where.mkdir(exist_ok=True,parents=True)
    trial.specimen=shape
    opts=trial.automatic_options
    trial.automatic_options=lambda ignored: opts(3.5)
    scope=trial.execution_scope
    def automatic(o,**kw):
        o['factorization']='automatic'
        return scope(o,**kw)
    trial.execution_scope=automatic
    trial.entry(key,'stock',0,where,tag,1)
    data=json.loads((where/(tag+'.json')).read_bytes())
    data['events']=dict(radial.counter) if method=='radial' else {}
    data['method']=method
    if tag.startswith('time'):
        prior=json.loads((where/(method+'.json')).read_bytes())
        for field in ['scene','quality','n','fields','backend','parts','rhs','seeds']:
            assert data[field]==prior[field],(field,key,tag)
    print(key,tag,data['events'],data['seconds'],data['peak'],flush=True)
    (where/(tag+'.json')).write_text(json.dumps(data,allow_nan=False))
if __name__=='__main__':run(*sys.argv[1:])
