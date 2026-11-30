"""Observe an unmodified public Automatic solve, optionally confirm a returned P1 result on precisely its own panels with P2."""
import argparse,copy,faulthandler,hashlib,json,os,re,resource,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
p=argparse.ArgumentParser();p.add_argument('tree',type=Path);p.add_argument('shape',choices=['kite','notch','axis']);p.add_argument('count',type=int);p.add_argument('target',type=float);p.add_argument('label');p.add_argument('--geometry-scale',type=float,default=1.);p.add_argument('--confirm-p3',action='store_true');p.add_argument('--frequency',type=float);p.add_argument('--six-limits',action='store_true');p.add_argument('--strict-rms',action='store_true');p.add_argument('--reference-order',type=int,default=0);a=p.parse_args()
root=Path(__file__).resolve().parent;sys.path.insert(0,str(a.tree.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.runs import quality
from ghost_backend.twod import solver
out=root/'results'/a.label;out.mkdir(exist_ok=True,parents=True);faulthandler.dump_traceback_later(8,repeat=True,file=(out/'stack').open('w'))
text=(root/'fixtures'/f'{a.shape}.geo').read_text()
if a.geometry_scale!=1.:
    lines=text.splitlines()
    for i,line in enumerate(lines):
        if re.match(r'^[ +.0-9-]+[0-9eE.+ -]*$',line) and len(line.split())==4:
            lines[i]=' '.join(format(float(v)*a.geometry_scale,'.17g') for v in line.split())
    text='\n'.join(lines)+'\n'
text=re.sub(r'(?m)^properties: 2 [-\d]+ ',f'properties: 2 {a.count} ',text);(out/'input.geo').write_text(text);snap=build_geometry_snapshot(*parse_geometry(text));freq=a.frequency or {'kite':4.2,'notch':2.5,'axis':2.5}[a.shape];angles=np.arange(0,360,2);kw=dict(geometry_snapshot=snap,frequencies_ghz=[freq],elevations_deg=angles.tolist(),geometry_units='meters');run=automatic_run('monostatic');opts=dict(run['execution_options'],blas_threads=1,assembly_threads=1);policy=quality.accuracy_target_policy('standard');policy['complex_max_limit']=a.target
if a.strict_rms: policy['complex_rms_limit']=a.target/2
if a.six_limits:
    t=a.target
    policy.update(complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)
rec=dict(geometry_scale=a.geometry_scale,frequency_ghz=freq,shape=a.shape,count=a.count,policy=policy,tag=a.label,phases=[],gates=[],public_status='pending',host=os.uname().nodename);start=time.perf_counter()
def write():
    rec['wall_s']=time.perf_counter()-start;rec['max_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (out/'record.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
def save_fields(res,path):
    d={}
    for name,channel in [('TE','VV'),('TM','HH')]:
        samples=res['co_solved_samples'][channel];d[name]=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in samples])
    np.savez_compressed(path,**d,angles=angles)

def metrics(res):
    m=res['metadata'];return dict(panels=m['panel_count'],degree=m['polynomial_degree'],largest_system=m['dense_largest_system'],gate=m['quality_gate']['passed'],channels={k:v['quality_gate']['values'] for k,v in m['channel_metadata'].items()},backend=m['execution_options']['factorization'])
orig=solver.solve_monostatic_rcs_2d; mesh=solver._build_panels;evaluate=quality.evaluate_mesh_convergence;last={}
def record_phase(*args,**kw):
    ticks=time.perf_counter();name=f'phase{len(rec["phases"])}';cache={}
    def capture(*args,**kwargs):
        panels=mesh(*args,**kwargs);cache['panels']=panels;return panels
    with patch.object(solver,'_build_panels',capture):res=orig(*args,**kw)
    coords=np.array([[x.p0,x.p1] for x in cache['panels']]);np.save(out/(name+'_panel_endpoints.npy'),coords);save_fields(res,out/(name+'.npz'))
    rec['phases'].append(dict(name=name,seconds=time.perf_counter()-ticks,**metrics(res)));last.update(snap=copy.deepcopy(kw['geometry_snapshot']),panels=cache['panels']);write();return res

def monitor(*args,**kw):
    r=evaluate(*args,**kw);rec['gates'].append({k:v for k,v in r.items() if isinstance(v,(str,float,int,bool))});write();return r
try:
 with cpu_allocation_scope(1):
    if a.reference_order:
        ro=dict(opts,factorization='dense',mesh_strategy='global',basis_order=a.reference_order)
        res=orig(**kw,execution_options=ro,strict_quality_gate=True,compute_condition_number=True);save_fields(res,out/'reference.npz');rec['reference']=metrics(res);rec['public_status']='reference'
    else:
        with patch.object(solver,'solve_monostatic_rcs_2d',record_phase),patch.object(quality,'evaluate_mesh_convergence',monitor):
            res=solver.solve_monostatic_rcs_2d_certified(**kw,execution_options=opts,mesh_convergence_policy=policy,solver_method=run['solver_method'])
        rec['public_status']='accepted';rec['accepted']=metrics(res);rec['accepted']['adaptive_mesh']=res['metadata'].get('adaptive_mesh');rec['accepted']['certified']=res['metadata'].get('mesh_convergence_certified');save_fields(res,out/'published.npz');rec['public_wall_s']=time.perf_counter()-start;write()
        if rec['accepted']['degree']==1:
            # Inject the exact accepted panels to isolate polynomial enrichment even if a selector would otherwise change them.
            higher=dict(opts,factorization='dense',basis_order=2,mesh_strategy='global');t=time.perf_counter();calls=[]
            def saved_panels(*args,**kwargs):calls.append(1);return last['panels']
            with patch.object(solver,'_build_panels',saved_panels):
                confirm=orig(**dict(kw,geometry_snapshot=last['snap']),execution_options=higher,strict_quality_gate=True,compute_condition_number=True)
            assert calls and confirm['metadata']['panel_count']==len(last['panels']);save_fields(confirm,out/'confirm_p2.npz');rec['confirmation']={**metrics(confirm),'seconds':time.perf_counter()-t,'physical_panel_mesh_sha256':hashlib.sha256(np.array([[x.p0,x.p1] for x in last['panels']]).tobytes()).hexdigest()}
            if a.confirm_p3:
                t=time.perf_counter()
                with patch.object(solver,'_build_panels',saved_panels):
                    cubic=orig(**dict(kw,geometry_snapshot=last['snap']),execution_options=dict(higher,basis_order=3),strict_quality_gate=True,compute_condition_number=True)
                assert cubic['metadata']['panel_count']==len(last['panels'])
                save_fields(cubic,out/'confirm_p3.npz')
                rec['confirmation_p3']={**metrics(cubic),'seconds':time.perf_counter()-t}

except Exception as e:
    import traceback
    rec['error']=str(e);rec['trace']=traceback.format_exc();rec['public_status']='rejected' if rec['public_status']=='pending' else rec['public_status']
finally:
    faulthandler.cancel_dump_traceback_later();write();print(a.label,rec['public_status'],[(s['panels'],s['degree']) for s in rec['phases']],rec.get('error','')[:160],round(rec['wall_s'],2),flush=True)
