"""Localize TE collocation error at fresh boundary points before looking at the far field."""
import argparse
import os
import sys
from pathlib import Path
from unittest.mock import patch
import json
import time
import resource
import numpy as np
from numpy.polynomial.legendre import legvander

parser=argparse.ArgumentParser()
parser.add_argument('gap_mm',type=float)
parser.add_argument('kind',choices=('stock','align'))
a=parser.parse_args()
root=Path(__file__).resolve().parent
tree=Path(os.getenv('CLAUDE_TREE',root.parent/'claude'))
sys.path.insert(0,str(tree/'audits/claude-2026-11-30/methods-survey'))
import nystrom_pec as ny
polys=[ny.fx.TWIN_A.copy(),ny.fx.TWIN_B.copy()]
polys[1][:,0]+=a.gap_mm*.001-.0003
original=ny.methods.split_graded
def split(poly,h,depth):
    v=original(poly,h,depth)
    body=int(poly[:,0].mean()>0)
    face_x=(poly[:,0].min() if body else poly[:,0].max())
    yproj=(-.015,.020)[body]
    out=[]
    for p,q in zip(v,np.roll(v,-1,axis=0)):
        out.append(p)
        if p[0]==q[0]==face_x and min(p[1],q[1])<yproj<max(p[1],q[1]):
            out.append(np.array([face_x,yproj]))
    return np.asarray(out)
t=time.perf_counter()
with patch.object(ny.methods,'split_graded',original if a.kind=='stock' else split):
    b=ny.Bodies(polys,15.,8,8,.5,32)
angles=np.arange(0.,360.,2.)
d=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
inc=np.exp(1j*b.k*b.z@d);inc_inside=np.exp(1j*b.k*b.inside@d)
A=np.vstack((.5*np.eye(len(b.z))-b.D,-b.Di))
x=np.linalg.lstsq(A,np.vstack((inc,inc_inside)),rcond=None)[0]
del A
# Sample a common physical y grid (20 micrometre interval) on the opposing faces.
# Avoid collocation nodes, polygon corners, or endpoints of a panel by design.
allcoords=[];rows=[]
for bi,m in enumerate(b.meshes):
    ynodes=np.linspace(polys[bi][:,1].min(),polys[bi][:,1].max(),2001)[:-1]+.0000037
    xf=polys[bi][:,0].min() if bi else polys[bi][:,0].max()
    pts=np.column_stack([np.full(len(ynodes),xf),ynodes])
    face=np.where((m.starts[:,0]==xf)&(m.ends[:,0]==xf))[0]
    owner=np.full(len(pts),-1)
    tt=np.zeros(len(pts))
    approx=np.zeros((len(pts),len(angles)),complex)
    offset=sum(len(q.z) for q in b.meshes[:bi])
    for panel in face:
        local=(ynodes-m.starts[panel,1])/(m.ends[panel,1]-m.starts[panel,1])
        mask=(local>=0)&(local<1)
        owner[mask]=panel;tt[mask]=local[mask]
        basis=legvander(2*tt[mask]-1,7)@m.inv_vander
        approx[mask]=basis@x[offset+panel*8:offset+(panel+1)*8]
    assert np.all(owner>=0)
    residual=.5*approx-np.exp(1j*b.k*pts@d)
    offset=0
    for sj,source in enumerate(b.meshes):
        _,D=ny.cc.layers(source,pts,b.k,48,owner if bi==sj else None,tt if bi==sj else None)
        residual-=D@x[offset:offset+len(source.z)]
        offset+=len(source.z)
    allcoords.append(pts);rows.append(residual)
key=f'trace-gap{a.gap_mm}-{a.kind}'
results={}
for bi,(pts,row) in enumerate(zip(allcoords,rows)):
    yproj=(-.015,.020)[bi]
    y=pts[:,1]; distance=np.abs(y-yproj)
    envelope=np.max(np.abs(row),axis=1)
    k=int(np.argmax(envelope))
    edge_dist=np.minimum(y-polys[bi][:,1].min(),polys[bi][:,1].max()-y)
    results[str(bi)]={'max':float(envelope[k]),'argmax_y':float(y[k]),'projected_y':yproj,'max_within_one_gap':float(np.max(envelope[distance<=a.gap_mm*.001])), 'max_away_3mm_own_and_projection':float(np.max(envelope[(edge_dist>=.003)&(distance>=.003)]))}
out=root/'results'/key
np.savez_compressed(str(out)+'.npz',angles=angles,xy0=allcoords[0],xy1=allcoords[1],max_angle_residual0=np.max(np.abs(rows[0]),axis=1),max_angle_residual1=np.max(np.abs(rows[1]),axis=1))
results['wall_s']=time.perf_counter()-t;results['peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
Path(str(out)+'.json').write_text(json.dumps(results,indent=2)+'\n')
print(key,results,flush=True)
