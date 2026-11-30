"""Test the actual extinction geometry; instrument Claude's equations, with a separate Galerkin reference."""
import argparse, os, sys, time, json, resource
from pathlib import Path
import numpy as np
from scipy import linalg
p=argparse.ArgumentParser(); p.add_argument('case',choices=['u','square','notch']);p.add_argument('method',choices=['ref','candidate']);p.add_argument('order',type=int);p.add_argument('depth',type=int);p.add_argument('--fix',choices=['none','inside','extra','replace'],default='none');p.add_argument('--offset',type=float,default=0.);p.add_argument('--panel',type=float,default=.5);p.add_argument('--ppw',type=float,default=5.);p.add_argument('--study',type=Path,default=Path(os.environ.get('SURVEY','../claude/audits/claude-2026-11-30/methods-survey')));p.add_argument('--out',type=Path,default=Path('results'));a=p.parse_args();a.out.mkdir(exist_ok=True)
study=a.study.resolve();sys.path[0:0]=[str(study),str(study.parents[1]/'claude-2026-11-29'/'discretization-study'/'vendor')]
from nystrom_pec import Bodies,cc,fx
from fx import methods
t=time.perf_counter();d=np.arange(0.,360.,2.);rad=np.deg2rad(d);directions=np.array([np.cos(rad),np.sin(rad)])
if a.case=='u':
 shape=np.array([[0,0],[10,0],[10,8],[8,8],[8,2],[2,2],[2,8],[0,8]],float)*.01;ghz=4.85
elif a.case=='square':
 shape=np.array([[0,0],[1,0],[1,1],[0,1]],float)*.6;ghz=cc.C0/2*np.sqrt(2)*(40/.6)/1e9
else:
 shape=fx.NOTCH;ghz=3.
ghz*=1+a.offset
fx.FIXTURES[a.case]=(ghz,[('conductor',2,0,0,fx.loop(shape))],{},1.0)
name=f'{a.case}-{a.method}-q{a.order}-d{a.depth}-{a.fix}-p{a.panel}-ppw{a.ppw}-k{a.offset}'
base=a.out/name
def dump(i,fields):
 np.savez_compressed(str(base)+'.npz',**fields,angles=d)
 i.update(case=a.case,ghz=ghz,elapsed_s=time.perf_counter()-t,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
 Path(str(base)+'.json').write_text(json.dumps(i,indent=2));print(json.dumps(i),flush=True)
if a.method=='ref':
 geo=fx.text(a.case,layers=a.depth,fixed=cc.C0/ghz/1e9/a.ppw);Path(str(base)+'.geo').write_text(geo)
 out=methods.ghost(geo,ghz,d,threads=1,basis_order=a.order,factorization='dense'); dump(out['info'],{k:out[k] for k in ['TE','TM']});sys.exit()
b=Bodies([shape],ghz,a.order,a.depth,a.panel);n=len(b.z);q=b.inside.copy();keep=np.zeros(len(q),bool)
for z,z1 in zip(shape,np.roll(shape,-1,0)):
 if z1[1]!=z[1]:
  y=q[:,1]
  keep ^= ((z[1]>y)!=(z1[1]>y)) & (q[:,0] < z[0]+(z1[0]-z[0])*(y-z[1])/(z1[1]-z[1]))
z_orig=q.copy()
if a.fix=='inside':
 q=q[keep];b.Di=b.Di[keep]
if a.fix in ['extra','replace']:
 # Fixed, non-symmetric incommensurate sampling in a CONVEX square, not used for the U.
 assert a.case=='square'
 rng=np.random.default_rng(428011);g=.6*rng.uniform(.13,.87,(13,2));_,more=cc.layers(b.meshes[0],g,b.k,b.near)
 if a.fix=='extra':q=np.vstack([q,g]);b.Di=np.vstack([b.Di,more])
 else:q=g;b.Di=more
inc=np.exp(1j*b.k*(b.z@directions));inc_in=np.exp(1j*b.k*(q@directions));nd=b.normal@directions
A=.5*np.eye(n)-b.D
AA=np.vstack([A,-b.Di]);bb=np.vstack([inc,inc_in])
x,_,rank,sv=linalg.lstsq(AA,bb,cond=np.finfo(float).eps*max(AA.shape),lapack_driver='gelsd',check_finite=False)
F=np.sum(b.w[:,None]*inc*(-1j*b.k*nd*x),axis=0)
i=dict(n=n,probes=len(q),default_outside=int((~keep).sum()),aug_cond=float(sv[0]/sv[-1]),rank=int(rank),smin=float(sv[-1]),smax=float(sv[0]),fitted_max=float(np.max(abs(inc_in+b.Di@x))),boundary_max=float(np.max(abs(A@x-inc))))
if a.case=='square':
 i['analytic_probe_mode_max']=float(np.max(abs(np.sin(40*np.pi*q[:,0]/.6)*np.sin(40*np.pi*q[:,1]/.6))))
# Run the unchanged indirect TM combined-field operator, excluding its redundant diagnostic full SVD.
phi=linalg.solve(.5*np.eye(n)+b.D-1j*b.k*b.S,-inc,check_finite=False)
TM=np.sum(b.w[:,None]*inc*(1j*b.k-1j*b.k*nd)*phi,axis=0)
dump(i,dict(TE=F,TM=TM,default_probes=z_orig,default_keep=keep,used_probes=q))
