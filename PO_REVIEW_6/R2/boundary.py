"""Separate arithmetic tie cases from geometric misses on open intervals."""
from body import *
from scipy.spatial.transform import Rotation
import pandas as pd

rows=[]
rng=np.random.default_rng(6699)
f=2.8
limit=.1*m.rungs_of([m.C0/(f*1.e9)])[0].max()
for k in range(12):
    rot=Rotation.random(random_state=rng).as_matrix()
    shift=rng.uniform(-.15,.15,3)
    def line(q):return m.to_axis_frame(np.asarray(q)@rot.T)
    def turn(q):return m.to_axis_frame(np.asarray(q)@rot.T+shift)
    for um in [-1.,0.,1.]:
        d=limit+um*1.e-6
        t=turn(np.concatenate([checks.box([-.179,0,.051],[0,.13,.052]),
                               checks.box([0,0,0],[.136,.13,.052+d],k%2)]))
        j=m.MeshBody(m.MeshShape(t),bounces=1)._joints
        p=turn([[[0.,.065,.052+d]]])
        into=line([[[0.,0.,-1.],[1.,0.,0.]]])
        normals=line([[[-1.,0.,0.],[0.,0.,1.]]])
        for mode in ['base','ray','ribbon']:
            with trial(mode):
                foot,sep=j._feet(p,into,normals,np.zeros((1,2)),np.array([j.shape.part[-1]]),.05)
            dist=foot[0,0,0]
            rows.append(dict(rotation=k,offset_um=um,method=mode,cutoff_mm=limit*1.e3,
                             found_mm=dist*1.e3,offset_m=dist-limit,retained=dist<=limit))
q=pd.DataFrame(rows)
print(q.groupby(['method','offset_um']).retained.sum())
q.to_csv(HERE/'boundary.csv',index=False)
