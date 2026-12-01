"""Far-panel Galerkin coefficient interpolation across a single frequency sweep.

One data point is all four 2x2 source/observer P1 nodal entries of each
of S and the observer-normal K. The two singular/quasi-singular branches
are outside this test. Run on one CPU. --ghost enables an unmodified GHOST
polynomial_quadrature.block check at two frequencies for each material.
"""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace
import numpy as np
from scipy.special import hankel2e
from scipy.interpolate import BarycentricInterpolator

SPEED = 299792458.0
MEDIA = {"air": 1.0 + 0j, "lossy_dielectric": 1.78 - .045j}
SEED = 3006291

def fixtures(n, medium, deg=16):
    rng = np.random.default_rng(SEED)
    # Distinct non-touching pairs, independent panel directions and lengths.
    # Minimum center separation is three times the longer element length.
    kmax = abs(2*np.pi*15e9/SPEED * medium)
    length = rng.uniform(.2, 2.85, (n, 2)) / kmax
    sep = 3 * length.max(axis=1) * (6.1 / (3*length.max(axis=1))) ** rng.uniform(size=n)
    angles = rng.uniform(0, 2*np.pi, (n, 3))
    unit = np.stack([np.cos(angles), np.sin(angles)], axis=-1)
    centers = np.stack((sep[:,None]*unit[:,0], np.zeros((n,2))),axis=1)
    sides = unit[:,1:] * length[:,:,None]
    normals = np.stack((unit[:,1:,1], -unit[:,1:,0]), axis=-1)
    x,w = np.polynomial.legendre.leggauss(deg)
    t,bw=(1+x)/2, w/2
    nodes = centers[:,:,None,:] + (t-.5)[None,None,:,None] * sides[:,:,None,:]
    diff=nodes[:,0,:,None,:]-nodes[:,1,None,:,:]
    distance=np.linalg.norm(diff,axis=-1)
    cosine=np.einsum('pxyd,pd->pxy',diff,normals[:,0])/distance
    basis=np.column_stack([1-t,t])*bw[:,None]
    return dict(length=length, sep=sep, distance=distance, cosine=cosine, basis=basis,
                centers=centers, sides=sides, normals=normals)

def k_of(f,medium):
    return 2 * np.pi * (f * 1e9) * medium / SPEED

def exact(frequencies,medium,g):
    ret=[]
    for f in frequencies:
        k=k_of(f,medium)
        z=k*g['distance']
        phase=np.exp(-1j*z)
        kernels=[.25j*hankel2e(0,z)*phase,
                 -.25j*k*hankel2e(1,z)*phase*g['cosine']]
        ret.append(np.stack([g['length'].prod(axis=1)[:,None,None]*
                             np.einsum('ai,pab,bj->pij',g['basis'],q,g['basis'],optimize=True)
                             for q in kernels],axis=1))
    return np.array(ret)

def multiplier(f,medium,sep,extract):
    if not extract:
        return np.ones((len(f),len(sep),2,1,1),dtype=complex)
    k = k_of(f,medium)
    phase = np.exp(1j*k[:,None]*sep[None,:])
    return (phase[:,:,None] * np.stack((np.sqrt(k),1/np.sqrt(k)),axis=-1)[:,None,:])[:,:,:,None,None]

def error(model,truth):
    # Strict relative norm for each panel pair, frequency and S/K operator,
    # including weak attenuated signals. This differs from far-field peak scoring.
    delta = np.linalg.norm(model-truth,axis=(-1,-2)) / np.linalg.norm(truth,axis=(-1,-2))
    return [float(x) for x in np.max(delta,axis=(0,1))]

def validate_ghost(path,medium,g):
    sys.path.insert(0, str(path / 'tools/GHOST'))
    from ghost_backend.twod.polynomial_quadrature import block
    result=[]
    for f in [2.17, 14.67]:
        direct=exact([f],medium,g)[0]
        for idx in [0,5,12]:
            elements=[]
            for j in range(2):
                c,side=g['centers'][idx,j],g['sides'][idx,j]
                elements.append(SimpleNamespace(panel_index=j,node_ids=(2*j,2*j+1),p0=c-side/2,p1=c+side/2,
                                  length=g['length'][idx,j],normal=g['normals'][idx,j]))
            shipped=np.array(block(*elements,k_of(f,medium),order=16))
            result.append(np.max(np.linalg.norm(direct[idx]-shipped,axis=(-1,-2))/np.linalg.norm(shipped,axis=(-1,-2))))
    return float(max(result))

def run(medium, fixture_count, ghost):
    g = fixtures(fixture_count, medium)
    validation=validate_ghost(ghost,medium,g) if ghost else None
    trials={}
    f0,f1=2.,15.
    # Random validation frequencies in each of 63 non-overlapping intervals.
    # None is reused as a training sample. Seed fixed before any results.
    rng=np.random.default_rng(20261201)
    hold=f0+(f1-f0)*(np.arange(63)+rng.uniform(.08,.92,63))/63
    tick=perf_counter(); truth=exact(hold,medium,g); direct_seconds=perf_counter()-tick
    for n in [4,8,12,16,24,32]:
        tick=perf_counter()
        loglo,loghi=np.log(f0),np.log(f1)
        t=np.cos(np.arange(n)*np.pi/(n-1))[::-1]
        train=np.exp((loglo+loghi)/2+(loghi-loglo)/2*t)
        values=exact(train,medium,g)
        train_seconds=perf_counter()-tick
        row={'train_seconds':train_seconds}
        for extract in (False,True):
            start=perf_counter()
            u=values*multiplier(train,medium,g['sep'],extract)
            interp=BarycentricInterpolator(np.log(train),u,axis=0,rng=123)
            model=interp(np.log(hold))/multiplier(hold,medium,g['sep'],extract)
            row['dephased' if extract else 'plain']={
               'max_pair_relative_S_K':error(model,truth),
               'eval_seconds':perf_counter()-start}
        trials[n]=row
    return dict(medium=[medium.real,medium.imag],pairs=fixture_count,held_out_frequencies=len(hold),
                max_separation_m=float(g['sep'].max()),direct_heldout_seconds=direct_seconds,
                shipping_block_crosscheck=validation,trials=trials)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pairs',type=int,default=64)
    p.add_argument('--ghost',type=Path)
    p.add_argument('--out',type=Path,default=Path('phase_frequency.json'))
    args=p.parse_args()
    results={name:run(m,args.pairs,args.ghost) for name,m in MEDIA.items()}
    args.out.write_text(json.dumps(results,indent=2)+'\n')
    for name,entry in results.items():
        print(name,entry['direct_heldout_seconds'],entry['shipping_block_crosscheck'])
        for order,v in entry['trials'].items():
            print(order,v['plain']['max_pair_relative_S_K'],v['dephased']['max_pair_relative_S_K'])
