"""Frozen component-map controller. This worker never opens any reference field."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time

import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.special import hankel2

POL = ('TE','TM')
ANGLE = np.arange(0.,360.,2.)
LEVELS = ((5,4),(7,8),(9,12),(10,15))
ANGULAR = (8,12,16,20,24,32,40)
CAP = max(ANGULAR)

def polygons(filename):
    chains=[]
    for line in filename.read_text().splitlines():
        words=line.split()
        if words and words[0]=='Segment:':
            chains.append([])
        if words and words[0]=='properties:':
            assert words[1]=='2' and words[3:]==['0','0','0']
        if len(words)==4 and not line.startswith(('properties:', 'Title:')):
            try: coords=list(map(float,words))
            except ValueError: continue
            chains[-1].append(coords)
    result=[]
    for rows in chains:
        coords=np.asarray(rows)
        np.testing.assert_allclose(coords[:,2:],np.roll(coords[:,:2],-1,axis=0),rtol=0,atol=1e-14)
        p=coords[:,:2].copy()
        if (p[:,0]@np.roll(p[:,1],-1)-p[:,1]@np.roll(p[:,0],-1))<0:
            p=p[::-1]
        result.append(p)
    if not result: raise ValueError('empty geometry')
    return result

def delta(a,b):
    return {s:float(np.max(abs(a[s]-b[s]))/min(np.max(abs(a[s])),np.max(abs(b[s])))) for s in POL}

class Cluster:
    def __init__(self,bodies,frequency):
        self.k=2*np.pi*frequency*1e9/299792458.
        self.centers=[(p.max(0)+p.min(0))/2 for p in bodies]
        local=[p-c for p,c in zip(bodies,self.centers)]
        self.radius=np.array([np.max(np.linalg.norm(p,axis=1)) for p in local])
        gaps=[np.linalg.norm(c-d)-self.radius[i]-self.radius[j] for i,c in enumerate(self.centers) for j,d in enumerate(self.centers[:i])]
        self.min_gap=min(gaps)
        self.keys=[]
        self.shapes={}
        for p,r in zip(local,self.radius):
            key=tuple(map(tuple,np.round(p,12)))
            self.keys.append(key)
            self.shapes[key]=(p,r)
        self.systems={}
    def system(self,L):
        if L in self.systems: return self.systems[L]
        n=np.arange(-L,L+1)
        phi=np.deg2rad(ANGLE)
        dirs=np.stack([np.cos(phi),np.sin(phi)])
        phase=np.exp(1j*self.k*(np.stack(self.centers)@dirs))
        hs=np.abs(hankel2(n[None,:], self.k*self.radius[:,None]))
        incident=(1j**n)[:,None]*np.exp(-1j*n[:,None]*phi)
        outgoing=(1j**n)[:,None]*np.exp(+1j*n[:,None]*phi)
        translation={}
        for i,c in enumerate(self.centers):
            for j,d in enumerate(self.centers):
                if i==j: continue
                dx,dy=c-d
                orders=np.arange(-2*L,2*L+1)
                radial=hankel2(orders,self.k*np.hypot(dx,dy))*np.exp(1j*orders*np.arctan2(dy,dx))
                T=radial[n[None,:]-n[:,None]+2*L]/hs[i,:,None]/hs[j,None,:]
                translation[i,j]=T
        inc=incident[None,:,:]*phase[:,None,:]/hs[:,:,None]
        emit=outgoing[None,:,:]*phase[:,None,:]/hs[:,:,None]
        self.systems[L]=(len(n),inc,emit,translation)
        return self.systems[L]
    def couple(self,maps,L):
        w,inc,emit,translations=self.system(L)
        m=len(self.keys)
        sel=slice(CAP-L,CAP+L+1)
        result={}
        for pol in POL:
            a=np.eye(m*w,dtype=complex)
            b=np.empty((m*w,len(ANGLE)),complex)
            for i,key in enumerate(self.keys):
                row=slice(i*w,(i+1)*w)
                local=maps[key][pol][sel,sel]
                b[row]=local@inc[i]
                for j in range(m):
                    if i!=j: a[row,j*w:(j+1)*w]-=local@translations[i,j]
            x=lu_solve(lu_factor(a,check_finite=False),b,check_finite=False)
            result[pol]= -4j*(emit*x.reshape((m,w,len(ANGLE)))).sum((0,1))
        if not all(np.isfinite(f).all() for f in result.values()): raise ValueError('non-finite field')
        return result

def solve(args):
    survey=Path(args.claude).resolve()/'audits'
    sys.path[:0]=[str(survey/'claude-2026-11-30/frontier-review'),str(survey/'claude-2026-11-30/methods-survey'),
                  str(survey/'claude-2026-11-29/discretization-study/vendor')]
    import tmap
    geo=survey/'claude-2026-11-30/frontier-review/inputs'/(args.case+'.geo')
    polys=polygons(geo)
    cluster=Cluster(polys,args.ghz)
    info={'case':args.case,'GHz':args.ghz,'target':args.target,'source':geo.name,'geometry_sha256':hashlib.sha256(geo.read_bytes()).hexdigest(),
        'bodies':len(polys),'distinct':len(cluster.shapes),'disk_gap_m':cluster.min_gap,'local_levels':[],'gates':[],'proposed':False}
    stored={'angles':ANGLE};out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'input.geo').write_bytes(geo.read_bytes())
    if cluster.min_gap<=0:
        info['reason']='enclosing disks intersect'
    else:
        steps=[];fields={}
        for q,depth in LEVELS:
            started=time.monotonic();maps={};nodes=[]
            for key,(poly,radius) in cluster.shapes.items():
                maps[key],n=tmap.local_map(poly,radius,args.ghz,CAP,q,depth)
                nodes.append(n)
            idx=len(steps);steps.append(maps)
            info['local_levels'].append(dict(order=q,depth=depth,unique_local_unknowns=nodes,construction_s=time.monotonic()-started))
            if not idx:continue
            def at(i,L):
                key=(i,L)
                if key not in fields:
                    f=cluster.couple(steps[i],L);fields[key]=f
                    for p in POL:stored[f'i{i}_L{L}_{p}']=f[p]
                return fields[key]
            for il,L in enumerate(ANGULAR):
                if il<2:continue
                now=at(idx,L)
                dlast=delta(at(idx,ANGULAR[il-1]),now)
                dearlier=delta(at(idx,ANGULAR[il-2]),at(idx,ANGULAR[il-1]))
                df=delta(at(idx-1,L),now)
                largest=max([*dlast.values(),*dearlier.values(),*df.values()])
                passes=largest<=args.target/3
                info['gates'].append(dict(local_level=idx,L=L,earlier_angular=dearlier,last_angular=dlast,local=df,largest=largest,passes=passes))
                if passes:
                    info.update(proposed=True,L=L,order=q,depth=depth)
                    stored.update(now);break
            if info['proposed']:break
        if not info['proposed']:info['reason']='budget exhausted'
    info.update(peak_worker_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                cpu_seconds=time.process_time())
    np.savez_compressed(out/'fields.npz',**stored)
    (out/'candidate.json').write_text(json.dumps(info,indent=2)+'\n')
    print(args.case,args.ghz,args.target,info['proposed'],info.get('L'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('claude');p.add_argument('case');p.add_argument('ghz',type=float);p.add_argument('target',type=float);p.add_argument('out')
    solve(p.parse_args())
