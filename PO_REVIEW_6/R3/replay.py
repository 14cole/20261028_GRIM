"""Independent retest of shallow bevels, split tubes and the production C integration."""
import os
from pathlib import Path
import sys
import time
import resource
import numpy as np
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_2/R8'
ROOT=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(ROOT), str(ROOT/'tools/GHOST'), str(OLD)]
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_mesh
from ghost_backend.assembly.fields import radar_frame_basis
import corner
assert Path(m.__file__).is_relative_to(ROOT)
REV=sys.argv[2]
if REV in ('native','fallback'):
    m.native_phase.ENABLED=REV=='native'
    assert m.native_phase.available()==(REV=='native')

def measure(body,frequency,az,el,coated):
    look,b=radar_frame_basis(az,el,90.)
    imp=None if not coated else m.coated_skin.bounded(m.coated_skin.skin_impedance(
                  ROOT/'GRIM_Backend/po/example/dielectric_100mil.csv',frequency))
    a=body.fields(look,frequency,impedance=imp,workers=1)
    x=a[:,:,[0,2,2,1]].reshape(len(look),-1,2,2)
    return np.einsum('nai,nfab,nbi->nfi',b,x,b).reshape(len(az),len(el),-1,2)

def stats(start):
    return dict(cpu_s=time.process_time()-start[1],wall_s=time.perf_counter()-start[0],
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
def save(name,meta,**kw):
    print(REV,name,meta,flush=True)
    np.savez_compressed(HERE/f'{REV}_{name}.npz',**kw,**meta)
def corner_trial(case,deg,bevel):
    corner.ARMS=tuple(zip([.145,.107],bevel))
    corner.DROP=np.tan(np.radians(deg))
    if REV=='old':
        checks=np.array([[[corner.double(a,e,corner.F,n) for e in corner.EL] for a in corner.AZ]
                         for n in [4096,16384]])
        np.savez_compressed(HERE/f'control_{case}.npz',double=checks)
    for flip in [False,True]:
        for pitch in (1.,.012) if case=='repeat' else (1.,):
            t=corner.mesh(pitch,flip)
            start=time.perf_counter(),time.process_time()
            shape=m.MeshShape(m.to_axis_frame(t))
            assert not shape.open_part_count and shape.part_count==1
            body=m.MeshBody(shape,bounces=2)
            total=measure(body,corner.F,corner.AZ,corner.EL,False)
            cost=stats(start)
            one=measure(m.MeshBody(shape,bounces=1),corner.F,corner.AZ,corner.EL,False)
            normal=getattr(shape,'bounce_normals',shape.corner_normals)
            dev=np.rad2deg(np.arccos(np.clip((normal*shape.normals[:,None]).sum(2),-1,1)))
            save(f'{case}_{len(t)}_{int(flip)}',cost,amp=total,double=total-one,
                 triangles=len(t),angle=deg,bevel_m=bevel,max_normal_deg=dev.max(),
                 tilted_triangles=np.count_nonzero(dev.max(1)>1e-5))
def rocket(coat):
    t=read_surface_mesh(str(ROOT/'GRIM_Backend/po/example/rocket.exo'))*.0254
    az=np.arange(2.,360.,15.)
    el=np.array([0.,17.])
    f=np.array([6.58,1.19,10.,3.77])
    start=time.perf_counter(),time.process_time()
    body=m.MeshBody(m.MeshShape(m.to_axis_frame(t)))
    a=measure(body,f,az,el,coat)
    cost=stats(start)
    turns=body.most_bounces
    b=np.concatenate([measure(body,np.array([x]),az,el,coat) for x in f],axis=2)
    c=measure(body,f[::-1].copy(),az,el,coat)[:,:,::-1]
    save('dielectric' if coat else 'bare',cost,amp=a,alone=b,reverse=c,az=az,el=el,GHz=f,
         triangles=len(t),most=turns)
if __name__=='__main__':
    if REV in ('old','bevel','native'):
        corner_trial('repeat',8.,[.026,.026])
        corner_trial('wide',4.5,[.064,.052])
        corner_trial('low',.8,[.064,.052])
    if REV!='old':
        for coat in (False,True):rocket(coat)
