"""Physical-trace Nyström on both CCW components, independent of the shipping algebra and quadrature."""
import sys,time,resource,json
from pathlib import Path
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from gap_fixtures import parts,geo,ANG,D
from quadrature import make_mesh,Mesh,layers
kind,g,ghz,h,l,p,q,folder=sys.argv[1:];g=float(g);ghz=float(ghz);h,l,p,q=map(int,(h,l,p,q));out=Path(folder);out.mkdir(parents=True,exist_ok=True)
arr=parts(kind,g,ghz,h,l); out.joinpath('mesh.geo').write_text(geo(arr,1));k=2*np.pi*ghz*1e9/299792458.;t0=time.perf_counter()
o1,o2=[make_mesh(v,p,0) for v in arr];cat=lambda a:np.concatenate([getattr(o1,a),getattr(o2,a)])
o=Mesh(*(cat(a) for a in ['starts','ends','lengths','panel_normal','z','weights','normal']),o1.t,np.concatenate([o1.owner,o2.owner+len(o1.starts)]),p,o1.inv_vander)
S,K=layers(o,o.z,k,q,o.owner,np.tile(o.t,len(o.starts)));inc=np.exp(1j*k*o.z@D);data={'angles':ANG}; rec={}
for pol in ['TE','TM']:
    A=.5*np.eye(len(K))-K if pol=='TE' else k*S;lu=lu_factor(A);rcond,_=zgecon(lu[0],np.linalg.norm(A,1)); sol=lu_solve(lu,inc)
    resid=max(np.linalg.norm(A@sol-inc,axis=0)/np.linalg.norm(inc,axis=0));kernel=-1j*k*(o.normal@D)*sol if pol=='TE' else k*sol
    data[pol]=np.sum(o.weights[:,None]*inc*kernel,axis=0);rec[pol]=dict(condition=1/rcond,residual=resid)
    if pol=='TE':
        xmin=arr[0][:,0].max(); xmax=arr[1][:,0].min(); ymin=max(np.min(arr[0][np.abs(arr[0][:,0]-xmin)<1e-12,1]),np.min(arr[1][np.abs(arr[1][:,0]-xmax)<1e-12,1])); ymax=min(np.max(arr[0][np.abs(arr[0][:,0]-xmin)<1e-12,1]),np.max(arr[1][np.abs(arr[1][:,0]-xmax)<1e-12,1])); facing=(np.minimum(abs(o.z[:,0]-xmin),abs(o.z[:,0]-xmax))<1e-12)&(o.z[:,1]>=ymin)&(o.z[:,1]<=ymax); rec['slot_TE_max']=float(np.max(abs(sol[facing]))); rec['slot_TE_angular_rms_max']=float(np.max(np.sqrt(np.mean(abs(sol[facing])**2,axis=1))));data['slot_TE_max_by_angle']=np.max(abs(sol[facing]),axis=0)
    assert resid<1e-9 and np.isfinite(data[pol]).all()
rec.update(wall_s=time.perf_counter()-t0,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,kind=kind,g=g,ghz=ghz,h=h,l=l,p=p,q=q,unknowns=len(K));(out/'record.json').write_text(json.dumps(rec,indent=1)+'\n');np.savez_compressed(out/'fields.npz',**data)
