"""Validate the research candidate for exact failure and control geometries using physical integrals."""
import argparse, os, sys, json, time, importlib
from pathlib import Path
import numpy as np
from reference import full_reference
from stable import install
from scipy.special import roots_legendre
here=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.twod.assembly import thin_gap

def make_z(x,y,k,which):
    z={}
    for prefix,line in [('o',x),('s',y)]:
        v=line[1]-line[0];n=np.array([v[1],-v[0]])/np.linalg.norm(v)
        z[prefix+'n']=n[None,:]
        for i in range(2): z[prefix+'p'+str(i)]=np.array(line[i])[None,:]
    z.update(k=k,obs_normal_deriv=which,want_s=True,want_k=True,degree=3,rtol=1e-9,max_depth=24)
    return z

def evaluate(method,z,maxdepth=None):
    importlib.reload(thin_gap)
    if method!='stock':install(thin_gap,method)
    geom=tuple(tuple(z[p+s] for s in ['p0','p1','n']) for p in ('o','s'))
    with np.errstate(all='ignore'):
        return thin_gap.thin_gap_moments(*geom,complex(z['k']),bool(z['obs_normal_deriv']),bool(z['want_s']),bool(z['want_k']),degree=int(z['degree']),rtol=float(z['rtol']),max_depth=int(z['max_depth']) if maxdepth is None else maxdepth)[0]

def compare(ref,wit,v,ka):
    norm=lambda x:np.linalg.norm(x.reshape(2,-1),axis=1)
    return dict(norm=norm(ref).tolist(),absolute=norm(v-ref).tolist(),ref_spread=norm(ref-wit).tolist(),physical_floor_ratio=(norm(v-ref)/np.maximum(norm(ref),ka)).tolist())

def main():
    p=argparse.ArgumentParser();p.add_argument('pair',type=Path);p.add_argument('--orders',type=int,nargs=2,default=(256,512));p.add_argument('--out',type=Path,default=here/'results/blocks');args=p.parse_args()
    z=dict(np.load(args.pair)); offset=np.array([.005,-.002]);v=np.array([.001,-.0004]);n=np.array([v[1],-v[0]])/np.linalg.norm(v)
    y=np.array([offset,offset+v])
    checks={'witness':z}
    for tag,h,tilt,end in [('parallel',.025,0.,.85),('inclined',.03,.13,.91),('stagger',.025,.01,1.12)]:
        x=np.array([y[0]+.12*v+h*.001*n,y[0]+end*v+(h+tilt)*.001*n])
        for deriv in (True,False):
            for kappa in (62.87535065855,106.1-2.9j):
                checks[f'{tag}-{deriv}-{kappa}']=make_z(x,y,kappa,deriv)
    rows={};arrays={}
    for case,z in checks.items():
        ref=full_reference(z,args.orders[1]);wr=full_reference(z,args.orders[0])
        arrays[case+'-reference']=ref;arrays[case+'-control']=wr
        rows[case]={}
        methods=['compensated','local','relative','stock'] if case=='witness' else ['stock','compensated']
        for method in methods:
            try:
                v=evaluate(method,z,None if method!='stock' or case!='witness' else 8)
                arrays[case+'-'+method]=v
                rows[case][method]=compare(ref,wr,v,np.finfo(float).eps)
            except FloatingPointError as exc:
                rows[case][method]={'refused':str(exc)}
        args.out.with_suffix('.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(case,rows[case] if case=='witness' else '',flush=True)
    np.savez_compressed(args.out.with_suffix('.npz'),**arrays)
if __name__=='__main__':main()
