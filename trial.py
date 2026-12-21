"""A run makes no Git or network calls. Single-frequency monostatic, one process per arm."""
from pathlib import Path
import sys,os,time,hashlib,json,types,resource
begin=time.perf_counter()
import numpy as np
from probe import ROOT,h,solver,sweep,execution_scope,automatic_options,compact_samples,sketch,sha
from cases import make,SPECS,geometry
from shapes import CASES,FREQ
G=ROOT/'main/tools/GHOST'
# Keep the known nontrivial challenge cases at the old panel scale.
EXTRA = {'insert35':'insert','backed35':'backed','islands35':'islands','loose35':'loose','prism35':'prism',
         'contrast40':'insert','contrast100':'insert','shift':'backed'}
def specimen(key):
    if key in EXTRA:
        s,path,units,f,_,p=make(G,EXTRA[key])
        if key.startswith('contrast'):
            s['dielectrics'][2][1]=key[8:]
            f=1.23
        if key=='shift':
            for pt in s['segments'][1]['point_pairs']:
                for i in ('1','2'):pt['x'+i]+=.005
            f=3.67
        return s,path,units,f,p
    if key.startswith('skew'):return sketch(int(key[4:])),str(G),'meters',3.,1
    if key=='wing8':return (*geometry(G,'foil'),8.,1)
    if key in ('magnetP2','offsetP2','finP3'):
        return (*geometry(G,key[:-2]),FREQ[key[:-2]],int(key[-1]))
    s,path,u=geometry(G,key)
    factor=2.25 if key!='foil' else 1.
    for seg in s['segments']:
        if factor!=1.:
            seg['properties'][1]=str(round(int(seg['properties'][1])*factor))
    return s,path,u,FREQ[key],1

def compare(x,y):
    rel=abs(x-y)/abs(y).max(axis=0)
    amp=abs(y)/abs(y).max(axis=0)
    ok=amp>=1.e-4
    ratio=x[ok]/y[ok]
    return dict(peak=float(rel.max()),vv=float(rel[:,0].max()),hh=float(rel[:,1].max()),
        misses=int(sum((rel>1e-10).ravel())),db=float(abs(20*np.log10(abs(ratio))).max()),
        phase=float(abs(np.angle(ratio,deg=True)).max()),weak=float(amp.min()),nulls=int((~ok).sum()),
        below=float(rel[~ok].max(initial=0.)))
def entry(key,arm,rep,where,tag,threads=1):
    where=Path(where)
    dense=arm=='dense'
    timed=tag.startswith('time')
    if arm not in ('stock','dense','tail','weighted'):
        import localfix
        localfix.install(h,arm)
    if arm=='tail':h._truncation_fraction=lambda targets:.05
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if arm=='weighted' else 'standard'
    s,path,units,f,p=specimen(key)
    scene=hashlib.sha256(json.dumps(({k:v for k,v in s.items() if k!='source_path'},units,f,p),sort_keys=True).encode()).hexdigest()
    draws=[]
    def draw(bits):
        assert bits==63
        first=7300100 if key.startswith('skew') else 4100500
        draws.append(first+100*rep+len(draws))
        return draws[-1]
    h.secrets=types.SimpleNamespace(randbits=draw)
    if rep:
        original=h.HMatrixOperator.__init__
        def init(self,*a,**kw):
            kw['seed']=20261017+rep
            return original(self,*a,**kw)
        h.HMatrixOperator.__init__=init
    saved=[]
    meshes=[]
    if not timed:
        original_solve=sweep.solve
        build=solver._build_linear_coupled_infos
        def track(m,*a,**kw):
            digest=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
            digest.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
            meshes.append(digest.hexdigest())
            return build(m,*a,**kw)
        solver._build_linear_coupled_infos=track
        def capture(factor,rhs,*a,**kw):
            x=original_solve(factor,rhs,*a,**kw)
            i=len(saved)
            assert x.shape==rhs.shape and np.isfinite(x).all()
            r=dict(shape=list(x.shape),b=sha(rhs),x=sha(x))
            if dense:
                assert factor._condition_scaling is not None
                r['audit']={}
                for filename in sorted(where.glob(f'*-x{i}.npy')):
                    name=filename.name.split('-')[0]
                    meta=json.loads((where/(name+'.json')).read_bytes())
                    c=meta['batches'][i]
                    y=np.load(filename,allow_pickle=False)
                    assert meta['scene']==scene and c['x']==sha(y) and c['b']==r['b'] and x.shape==y.shape
                    p0,q=factor.backward_errors_by_column(y,rhs,rhs-factor.a@y)
                    assert np.isfinite(q).all() and np.isfinite(p0).all()
                    r['audit'][name]=[float(p0.max()),float(q.max()),int((p0>1e-12).sum()),int((q>1e-12).sum())]
            else:
                with (where/f'{tag}-x{i}.npy').open('xb') as fp: np.save(fp,x,allow_pickle=False)
            saved.append(r)
            return x
        sweep.solve=capture
    budget=(13. if key=='skew3000' else 5.) if dense else (3.4 if key=='skew3000' else 2.0)
    opts=dict(automatic_options(budget),basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=threads,blas_threads=threads,
         factorization='dense' if dense else 'compressed',rhs_compression='off' if dense else 'auto')
    if dense:opts.update(dense_residual_storage='memory')
    start=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples():
        z=solver.solve_monostatic_rcs_2d(s,[f],list(range(361)),geometry_units=units,material_base_dir=path,
             strict_quality_gate=True,compute_condition_number=True)
    end=time.perf_counter()
    md=z['metadata']
    assert [(v['theta_inc_deg'],v['polarization']) for v in z['samples']]==[(a,pol) for a in range(361) for pol in ('VV','HH')]
    result=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag'])for v in z['samples']],'<c16').reshape(361,2)
    backend=md['linear_backend']
    assert md['quality_gate']['passed'] and np.isfinite(result).all()
    if not timed:assert len(saved)==4 and len(set(meshes))==1
    parts=[{k:t['compressed'].get(k) for k in ('geometry_coefficients','max_rank','retained_bytes','sampled_rows','dense_interaction_lists','shared_query_targets','sampled_row_error')} for t in md.get('compressed_factors',[]) or []]
    report=dict(key=key,arm=arm,rep=rep,tag=tag,threads=threads,scene=scene,mesh=meshes[0] if meshes else None,
        seeds=draws,n=md['dense_largest_system'],backend=backend,quality=md['quality_gate']['passed'],condition=md['condition_est_max'],
        fields=sha(result),seconds=end-start,elapsed=end-begin,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        rhs=md['dense_rhs_column_count'],stages=md['runtime_profile']['stage_seconds'],parts=parts,batches=saved,
        correction=localfix.summary() if 'localfix' in locals() else {})
    if not timed:
        if dense:
            report['comparisons']={}
            for name in saved[0]['audit']:
                meta=json.loads((where/(name+'.json')).read_bytes())
                y=np.load(where/(name+'.npy'),allow_pickle=False)
                assert sha(y)==meta['fields'] and meta['mesh']==meshes[0]
                report['comparisons'][name]=compare(y,result)
        with (where/(tag+'.npy')).open('xb') as fp:np.save(fp,result,allow_pickle=False)
    with (where/(tag+'.json')).open('x') as fp:json.dump(report,fp,allow_nan=False)
    print(key,tag,md['dense_largest_system'],backend,round(end-start,3),report['correction'],flush=True)

if __name__=='__main__':
    entry(sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4],sys.argv[5],int(sys.argv[6]) if len(sys.argv)>6 else 1)
