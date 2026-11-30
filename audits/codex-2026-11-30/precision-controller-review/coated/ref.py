"""Compute a fresh independent reference on the literal nested rectangles."""
import argparse,sys,json,time,resource
from common import *
from scipy import linalg
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('case',choices=FREQ);p.add_argument('scheme',choices=['nys','gal']);p.add_argument('mid',type=int);p.add_argument('layers',type=int);p.add_argument('order',type=int);a=p.parse_args();start=time.monotonic()
ext=subdiv(OUTER,a.mid,a.layers);core=subdiv(CORE,a.mid,a.layers);out=HERE/'references';out.mkdir(exist_ok=True);tag=f'{a.case}-{a.scheme}-m{a.mid}-d{a.layers}-p{a.order}'; geo=geometry(ext,core,1);(out/(tag+'.geo')).write_text(geo);f=FREQ[a.case];diags={}
if a.scheme=='nys':
    sys.path.insert(0,str(HERE/'vendor'));import boundary as mod;from green import points,constraints,guarded_solve
    k=2*np.pi*f*1e9/C; k1=k*np.sqrt(EPS*MU);o=mod.make_mesh(ext,a.order,0);c=mod.make_mesh(core,a.order,0);n=len(o.z);d=np.array([np.cos(np.deg2rad(ANGLES)),np.sin(np.deg2rad(ANGLES))]);inc=np.exp(1j*k*o.z@d)
    blocks,_=mod._operators(o,c,k,k1,34,False);B=np.zeros((2*n+len(c.z),len(ANGLES)),complex);B[:n]=inc
    seeds=points(OUTER,CORE,11+3*a.order,(8,8,8)); held=points(OUTER,CORE,324,(10,10,10));fields={'angles':ANGLES}
    for pol,beta in [('TE',EPS),('TM',MU)]:
        A=mod._system(blocks,pol,beta);co,r=constraints(o,c,k,k1,beta,pol,seeds,d,36,'all'); x,cond=guarded_solve(A,B,co,r); hu,hb=constraints(o,c,k,k1,beta,pol,held,d,37,'all')
        diags[pol]=dict(condition=cond,max_holdout=float(abs(hu@x-hb).max()),residual=float(np.max(np.linalg.norm(A@x-B,axis=0)/np.linalg.norm(B,axis=0))))
        fields[pol]=np.sum(o.weights[:,None]*inc*(k*x[n:2*n]-1j*k*(o.normal@d)*x[:n]),axis=0)
    diags['n']=len(B)
else:
    sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    snap=build_geometry_snapshot(*parse_geometry(geo));opt=dict(mesh_strategy='global',mesh_grading=False,basis_order=a.order,assembly_threads=1,blas_threads=1,factorization='dense',rhs_compression='off',far_quadrature_order=22)
    with cpu_allocation_scope(1): result=solve_monostatic_rcs_2d(snap,[f],ANGLES.tolist(),geometry_units='meters',strict_quality_gate=True,execution_options=opt)
    fields,diags=samples(result)
np.savez_compressed(out/(tag+'.npz'),**fields);d=dict(case=a.case,frequency_ghz=f,geometry=tag+'.geo',diagnostics=diags,mid=a.mid,layers=a.layers,order=a.order,wall_s=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024);(out/(tag+'.json')).write_text(json.dumps(d,indent=1,default=str)+'\n');print(tag,d['wall_s'],d['peak_mib'],flush=True)
