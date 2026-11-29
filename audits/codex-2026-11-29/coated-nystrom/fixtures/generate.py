"""Generate three literal synthetic PEC-core / dielectric-coating polygon fixtures."""
from pathlib import Path
import argparse
import json
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
center=np.array([.011,-.007])
freq=2.5
eps=[2.6,-.12]
mu=[1.15,-.04]
angles=np.arange(0,360,2,dtype=float)
def curves(n,axes,phase=0.,variation=0.):
    t=2*np.pi*np.arange(n)/n + phase
    r=1+variation*np.sin(3*t+.2)
    return np.column_stack((axes[0]*r*np.cos(t),axes[1]*r*np.sin(t))) + center

def inward_dist(outer,points):
    edges=np.roll(outer,-1,axis=0)-outer
    left=np.column_stack((-edges[:,1],edges[:,0]))/np.linalg.norm(edges,axis=1)[:,None]
    return np.sum((points[None,:,:]-outer[:,None,:])*left[:,None,:],axis=2),left

def scene(name,outer,inner,details):
    distances,left=inward_dist(outer,inner)
    assert np.min(distances)>0
    assert min(np.min(inward_dist(outer,outer)[0]),np.min(inward_dist(inner,inner)[0]))>-1e-12
    meta=dict(name=name,outer_ccw=outer.tolist(),core_ccw=inner.tolist(),eps_r=eps,mu_r=mu,
              frequency_ghz=freq,angles_deg=angles.tolist(),reference_origin_m=[0.,0.],
              geometry_units='meters',minimum_outer_support_distance_m=float(distances.min()),
              **details)
    (args.output/(name+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
    for suffix,sub in [('',1),('_auto',0)]:
        lines=[f'Title: Synthetic {name} literal PEC core and homogeneous dielectric coating']
        for label,points,ty in [('coating outer',outer,3),('PEC core',inner,4)]:
            cw=points[::-1]
            lines += [f'Segment: {label}',f'properties: {ty} {sub} 0 1 0']
            lines.extend(' '.join(f'{x:.17g}' for x in (*a,*b)) for a,b in zip(cw,np.roll(cw,-1,axis=0)))
        lines += ['IBCS_Resistances:', '', 'Dielectrics:', '1 2.6 -0.12 1.15 -0.04','']
        (args.output/(name+suffix+'.geo')).write_text('\n'.join(lines))
    print(name,len(outer),len(inner),float(distances.min()),flush=True)

regular_outer=curves(32,(.05,.05))
regular_core=curves(32,(.035,.035))
scene('regular32',regular_outer,regular_core,dict(circle_center_m=center.tolist(),radius_core_m=.035,radius_outer_m=.050))
outer=curves(10,(.056,.047),phase=.21,variation=.035)
core=curves(8,(.034,.024),phase=-.08,variation=.055)+np.array([.004,-.002])
scene('asymmetric',outer,core,{})
distance,left=inward_dist(outer,core)
target=.0008
allow=left[:,0]<0
shift=np.min((distance[allow]-target)/(-left[allow,0,None]))
narrow=core+np.array([shift,0.])
assert np.isclose(inward_dist(outer,narrow)[0].min(),target)
scene('near_gap',outer,narrow,dict(core_translation_from_asymmetric_m=[float(shift),0.]))
