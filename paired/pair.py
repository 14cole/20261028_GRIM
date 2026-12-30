"""Backend-only prototype. No disk writes to the pinned source tree.

Run one frequency per process. The substitutions are process global and must
not be used concurrently in threads. Leave the production quality gates on.
"""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from types import SimpleNamespace
from time import perf_counter
import resource,json,sys,os,argparse,traceback
import numpy as np
from ghost_backend.twod import solver as s,geometry as geo,adaptive_geometry as ag
from ghost_backend.twod.preparation import prepare_geometry
from ghost_backend.execution.options import automatic_options,option
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
here=Path(__file__).resolve().parent
cases=json.loads((here/'cases.json').read_text())
pols=['HH','VV']
class Unmatched(RuntimeError):pass

def drawing(tag,filled,unit='meters'):
    L,H,X,W,D,er,ei,_=cases[tag]
    a,b,y=X-W/2,X+W/2,H/2
    skin=[(b,y),(L/2,y),(L/2,-y),(-L/2,-y),(-L/2,y),(a,y)]
    parts=([('2 0 0 0 0',skin),('3 0 0 1 0',[(a,y),(b,y)]),
             ('4 0 0 1 0',[(a,y),(a,y-D),(b,y-D),(b,y)])]
           if filled else [('2 0 0 0 0',skin+[(b,y)])])
    scale=1000 if unit=='meters' else 25.4
    text='Title: rectangular flush seam '+tag+'\n'
    for i,(props,path) in enumerate(parts):
        text+=f'Segment: side{i} {props[0]}\nproperties: {props}\n'
        for p,q in zip(path,path[1:]):
            text+=' '.join(format(x/scale,'.17g') for x in (*p,*q))+'\n'
    return text+f'IBCS_Resistances:\nDielectrics:\n1 {er} {ei} 1 0\n'

def amplitudes(r):
    return np.array([[complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][p]] for p in pols])

def exterior(panels):
    return np.array([np.r_[p.p0,p.p1] for p in panels if p.seg_type in (2,3)])

def canonical(edges):
    return edges[np.lexsort(edges.T[::-1])]

def verify(a,b):
    if a.shape!=b.shape or not np.array_equal(canonical(a),canonical(b)):
        raise Unmatched('Exterior edges differ, including orientation.')
    return True

def master_map(panels):
    groups={}
    for p in panels:
        if p.seg_type in (2,3):
            group=groups.setdefault(p.primitive_key,[p.p0])
            if not np.array_equal(group[-1],p.p0):raise Unmatched('broken chain')
            group.append(p.p1)
    master={tuple(np.r_[v[0],v[-1]]):np.asarray(v) for v in groups.values()}
    if len(master)!=6:raise Unmatched('expected five exterior runs plus mouth')
    return master

def solve(tag,f,filled,ang,unit,cap=8,source=None):
    start=perf_counter()
    snap=build_geometry_snapshot(*parse_geometry(drawing(tag,filled,unit)))
    _,_,mat,scale=prepare_geometry(snap,None,unit)
    wl=geo._mesh_wavelength_for_snapshot(snap,mat,f)[0]
    ref=sum(n for n,_ in geo._reference_panel_counts(snap,scale,wl,mat,[f]))
    meshes=[];tested=[]
    orig_build,orig_compare,orig_start=s._build_panels,s._finish_certified_2d_pair,ag.starting_coarsening
    def build(*args,**kwargs):
        panels=orig_build(*args,**kwargs)
        meshes.append((option('basis_order',1),panels))
        if source is not None:
            verify(source.edges,exterior(panels))
        return panels
    def compare(lo,hi,policy):
        result=orig_compare(lo,hi,policy)
        tested.append(amplitudes(lo))
        return result
    def start_at(*args,**kwargs):
        factor,why=orig_start(*args,**kwargs)
        if factor is None:return factor,why
        if source is not None:return source.info['factor'],''
        return min(cap,factor),why
    def replay(pts,*args,**kwargs):
        # Original vertices define which edge. Match coordinates, regardless of
        # segment labels. Return only the abscissas. Rebuild all material data.
        key=tuple(np.r_[pts[0],pts[-1]])
        if key not in source.master:raise Unmatched('missing oriented primitive')
        return source.master[key].copy()
    with ExitStack() as scope:
        scope.enter_context(patch.object(s,'_build_panels',build))
        scope.enter_context(patch.object(s,'_finish_certified_2d_pair',compare))
        if cap<8 or source is not None:
            scope.enter_context(patch.object(ag,'starting_coarsening',start_at))
        if source is not None:
            scope.enter_context(patch.object(geo,'_grade_primitive_ends',replay))
        result=s.solve_monostatic_rcs_2d_certified(snap,[f],ang.tolist(),geometry_units=unit,
            execution_options=dict(automatic_options(),assembly_threads=1,blas_threads=1))
    m=result['metadata'];ad=m.get('adaptive_mesh',{});steps=ad.get('steps',[])
    degrees=[i['polynomial_degree'] for i in steps]
    info=dict(ref=ref,panels=m['panel_count'],factor=ad.get('initial_coarsening'),degrees=degrees,
              cond=m.get('condition_est_max'),cert=m['mesh_convergence_certified'],
              change=m['mesh_convergence']['max_abs_db'],used=ad.get('used'),backend=ad.get('final_backend'))
    if not info['cert']:raise Unmatched('whole-body certificate failed')
    if not meshes or not tested:raise Unmatched('missing mesh or field evidence')
    last=meshes[-1][1]
    edges=exterior(last)
    info['outside']=len(edges)
    info['candidate']=bool(ad.get('used') and degrees==[2,3] and len(last)==m['panel_count'])
    if info['candidate']:
        # Each direct solve builds one mesh per degree or reuses the earlier construction.
        for degree,panels in meshes:verify(edges,exterior(panels))
    if source is not None:
        if not info['candidate']:raise Unmatched('intact h retry or fallback')
        verify(source.edges,edges)
    info['seconds']=perf_counter()-start
    return SimpleNamespace(edges=edges,master=master_map(last) if info['candidate'] and filled else None,
                           info=info,z=amplitudes(result),lo=tested[-1])

def gate(z,q):
    # Assess the signal of interest at two polynomial degrees.
    peak=abs(z).max(axis=1,keepdims=True)
    if not np.all(peak>0):return False,[[None,None]]*2
    mask=abs(z)>=.01*peak
    db=abs(20*np.log10(np.maximum(abs(q),1.e-290)/np.maximum(abs(z),1.e-290)))
    err=np.column_stack([np.where(mask,db,0).max(axis=1),(abs(z-q)/peak).max(axis=1)])
    return bool(np.all(err[:,0]<=1.5) and np.all(err[:,1]<=.01)),err.tolist()

def pair(fill,plain,paired):
    same=fill.edges.shape==plain.edges.shape and np.array_equal(canonical(fill.edges),canonical(plain.edges))
    if paired:
        if not fill.info['candidate'] or not plain.info['candidate']:raise Unmatched('unmatched comparison levels')
        verify(fill.edges,plain.edges)
    z=fill.z-plain.z;q=fill.lo-plain.lo
    ok,metrics=gate(z,q)
    return dict(equal=same,signal_check=ok,delta_checks=metrics),z,q

def execute(tag,f,mode='study',cap=8,unit='meters',step=5.,directory='raw'):
    # study shares the unchanged filled solve for screening. Baseline and common
    # timing modes are fresh pairs and never reuse a solution from another mode.
    path=here/directory
    path.mkdir(parents=True,exist_ok=True)
    name=f'{tag}_{f:g}_{mode}{cap}_{unit}_{step:g}'
    start=perf_counter()
    ang=np.arange(0.,180.0001,step)
    meta=dict(tag=tag,f=f,mode=mode,cap=cap,unit=unit,step=step)
    data=dict(angles=ang)
    def store(label,x):
        data[label]=x.z;data[label+'_lo']=x.lo;data[label+'_edges']=x.edges
        meta[label]=x.info
    try:
        fill=solve(tag,f,True,ang,unit,cap)
        store('fill',fill)
        for label in (['base','match'] if mode=='study' else [mode]):
            matched=label=='match'
            if matched and fill.master is None:raise Unmatched('filled h retry or fallback')
            plain=solve(tag,f,False,ang,unit,cap,fill if matched else None)
            store(label,plain)
            check,delta,low=pair(fill,plain,matched)
            meta[label].update(check)
            data[label+'_diff']=delta;data[label+'_diff_lo']=low
        meta['status']='complete'
    except Exception as ex:
        meta.update(status='refusal',reason=str(ex)[:700])
        traceback.print_exc()
    np.savez(path/(name+'.npz'),**data)
    (path/(name+'.json')).write_text(json.dumps(meta))
    meta.update(elapsed=perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (path/(name+'.json')).write_text(json.dumps(meta,indent=2))
    print(name,meta['status'],round(meta['elapsed'],2),
          [(t,meta[t]['ref'],meta[t]['panels'],meta[t].get('signal_check')) for t in ('fill','base','match') if t in meta],
          meta.get('reason',''),flush=True)
    return meta
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('tag');a.add_argument('f',type=float)
    a.add_argument('mode',nargs='?',choices=['study','base','match'],default='study')
    a.add_argument('--cap',type=float,default=8);a.add_argument('--unit',default='meters')
    a.add_argument('--step',type=float,default=5.);a.add_argument('--directory',default='raw')
    x=vars(a.parse_args());x['cap']=float(x['cap'])
    if x['cap'].is_integer():x['cap']=int(x['cap'])
    execute(**x)
