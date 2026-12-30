"""Reconstruct the submitted round-body detection and simplify step from the exact R8 STL."""
from pathlib import Path
import sys,os
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import po
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.geometry.surface import read_surface_blocks
assert Path(rb.__file__).resolve().is_relative_to(Path(os.environ['GRIM_ROOT']).resolve())
def run():
    t=po.g.exterior('full',3)
    with po.tab.tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'large.stl'
        po.tab.stl(src,t)
        loaded=read_surface_blocks(str(src))[0]
    m=po.tab.m
    shape=m.MeshShape(m.to_axis_frame(loaded))
    body=m._round_body_of(shape,'meters',None)
    axis=body.axis
    foot=body.foot
    nose=m.to_axis_frame(np.array([0.,0.,1.]))
    out=dict(axis=axis,foot=foot,nose=nose,outline=body.outline,sides=body.sides,shown=body.shown,
             triangles=len(t),drawn=body.drawn)
    out["bare_triangles"]=len(rb.mesh_of(body,rb.NEAR*.299792458/10)[0])
    print('detected',axis,foot,nose,body.sides,body.shown,body.outline.shape,out["bare_triangles"])
    for f in (3,5):
        mid=0.5*(body.outline[:,1].max()+body.outline[:,1].min())
        away=rb.NEAR*.299792458/f
        line,_=rb.simplified(body.outline-[0.,mid],body.skin,away)
        line=rb._leveled(line,.1*away)
        line[[0,-1],0]=0.
        line[:,1]+=mid
        print(f,'ends',line[:2],line[-2:],flush=True)
        out[f'line{f}']=line
    np.savez_compressed(HERE/'outline.npz',**out)
if __name__=='__main__':run()
