"""Check whether a baseline respecting the four GHOST traces reverses a factor advantage."""
import argparse, json
from pathlib import Path
import numpy as np
from factor import ComplementaryFactor, cpu_wall, rank_for_frobenius, relative_errors, svd_arrays, byte_count


def run(base, pol, depth, tolerance, local_fraction):
    full = np.load(base.with_suffix('.'+pol+'.npy'))
    n = full.shape[0]
    parts = [(i,j) for i in range(2) for j in range(2)]
    traces = {k: np.array(full[k[0]::2,k[1]::2],order='C') for k in parts}
    def build_butterfly():
        return {k: ComplementaryFactor(a,depth,local_fraction*tolerance) for k,a in traces.items()}
    def build_svd():
        factors={}
        for k,a in traces.items():
            u,s,v=svd_arrays(a)
            rank=rank_for_frobenius(s,tolerance)
            while True:
                left=(u[:,:rank]*s[:rank]).copy(order='C')
                right=v[:rank].copy(order='C')
                if np.linalg.norm(a-left@right)<=tolerance*np.linalg.norm(a):
                    break
                rank+=1
            factors[k]=(left,right)
        return factors
    bf,btime=cpu_wall(build_butterfly)
    ordinary,stime=cpu_wall(build_svd)
    def apply_b(rhs):
        out=np.empty_like(rhs)
        for i in range(2):
            out[i::2]=bf[i,0].apply(rhs[::2])+bf[i,1].apply(rhs[1::2])
        return out
    def apply_s(rhs):
        out=np.empty_like(rhs)
        for i in range(2):
            value=np.zeros((n//2,rhs.shape[1]),dtype=rhs.dtype)
            for j in range(2):
                left,right=ordinary[i,j]
                value+=left@(right@rhs[j::2])
            out[i::2]=value
        return out
    identity=np.eye(n,dtype=full.dtype)
    rng=np.random.default_rng(120126)
    rhs=rng.standard_normal((n,180))+1j*rng.standard_normal((n,180))
    times={k:[] for k in ('butterfly','ordinary')}
    errors={}
    methods={'butterfly':apply_b,'ordinary':apply_s}
    mats={}
    for key,method in methods.items():
        mats[key]=method(identity)
        errors[key]=relative_errors(full,mats[key])
        method(rhs)
    for i in range(7):
        keys=list(methods)
        for key in (keys if i%2==0 else keys[::-1]):
            _,t=cpu_wall(lambda:methods[key](rhs))
            times[key].append(t)
    return dict(depth=depth,local_fraction=local_fraction,parts=['exterior_field','interior_field','exterior_flux','interior_flux'],
                ordinary_ranks=[v[0].shape[1] for v in ordinary.values()],
                BF_storage=[v.storage() for v in bf.values()],
                factor_bytes=dict(butterfly=sum(v.storage()['total'] for v in bf.values()),
                                 ordinary=sum(byte_count(list(v)) for v in ordinary.values())),
                construction=dict(butterfly=btime,ordinary_svd_including_check=stime),error=errors,
                application=dict(columns=180,seed=120126,
                                 median_cpu_s={key:float(np.median([r['cpu_s'] for r in rows])) for key,rows in times.items()},
                                 median_wall_s={key:float(np.median([r['wall_s'] for r in rows])) for key,rows in times.items()},
                                 repeats=times))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('pol');p.add_argument('out',type=Path)
    p.add_argument('--local-fraction',type=float,default=.3)
    a=p.parse_args()
    result=run(a.base,a.pol,2,1e-12,a.local_fraction)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(a.pol,result['factor_bytes'],result['error'],result['application']['median_cpu_s'],flush=True)
