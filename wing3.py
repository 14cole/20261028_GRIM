"""8 GHz paired operator probe. Stops at validation. Never returns a rejected solve."""
from probe import ROOT,h,solver,execution_scope,automatic_options,compact_samples,sha
from ghost_backend.runs.inputs import load_geometry_snapshot
import numpy as np
import os,sys,time,hashlib,json,types,resource

class Finished(BaseException): pass

def run(variant,threads):
    os.environ['GHOST_HMATRIX_EXPERIMENT']='standard'
    s,d=load_geometry_snapshot(str(ROOT/'main/tools/GHOST/ghost_backend/airfoil.geo'),{})
    digest=hashlib.sha256(json.dumps({k:v for k,v in s.items() if k!='source_path'},sort_keys=True).encode()).hexdigest()
    assert digest=='339683f54d182d3b9450963e605479197142cbfc957bbaa3cf9fde3cb109084d'
    seed=1108550776434041670
    h.secrets=types.SimpleNamespace(randbits=lambda n:seed)
    original=h.HMatrixOperator._validate
    rc=h.recompress
    saved=[]
    def capture(u,v,tolerance):
        left,right=rc(u,v,tolerance)
        if u.shape[0]==1069 and v.shape[1]==356:
            saved.append((u.copy(),v.copy(),left.copy(),right.copy(),float(tolerance)))
        return left,right
    h.recompress=capture
    if variant=='tail':h._truncation_fraction=lambda targets:.05
    elif variant=='tenth':
        original_tail=h._truncation_fraction
        h._truncation_fraction=lambda targets:.1*original_tail(targets)
    elif variant=='fit':h.fit_tolerance=lambda oracle:1.e-13
    elif variant in ('observe','strata','local'):
        import balance
        balance.install(h)
    else:assert variant=='stock'
    visits=[]
    ops=[]
    def examine(op):
        outcome='pass'
        try:original(op)
        except h.HMatrixRejected as e:outcome=str(e)
        rec=dict(pol=op.oracle.pol,seed=op.validation_seed,n=int(op.n),tol=op.tolerance,fraction=op.svd_fraction,sampled=float(op.sampled_row_error),
                 scaled=float(op.scaled_sampled_row_error),outcome=outcome,
                 sampled_dof=int(op.order[op.sample_rows[op.sampled_row_errors.argmax()]]),
                 maxrank=int(max(b.rank or 0 for b in op.far)),
                 payload=int(sum(b.nbytes for b in op.near+op.far+op.dense_far)))
        visits.append(rec)
        print('gate',rec,flush=True)
        assert op.n==22794
        if op.validation_seed is not None:
            ops.append(op)
        if outcome!='pass' or len(ops)==2:raise Finished()
    h.HMatrixOperator._validate=examine
    opts=dict(automatic_options(12.),assembly_threads=threads,blas_threads=threads,basis_order=1,
              mesh_strategy='global',factorization='automatic',angle_batch_size=256,rhs_compression='auto')
    start=time.perf_counter()
    # Keep a reference to both operators and inspect while their query context is live.
    def gate(op):
        try:examine(op)
        except Finished:
            dest=ROOT/'local'/('foil-'+variant)
            dest.mkdir()
            data=dict(pin=digest,variant=variant,seed=seed,threads=threads,visits=visits,
                      elapsed=time.perf_counter()-start,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                      saved=len(saved),details=[])
            (dest/'gate.json').write_text(json.dumps(data)+'\n')
            for o in ops:
                a=analyze(o,saved,rc,dest)
                data['details'].append(a)
                print('inspect',o.oracle.pol,str(a)[:450],flush=True)
            data.update(diagnostic_wall=time.perf_counter()-start,
                        diagnostic_peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            (dest/'results.json').write_text(json.dumps(data,allow_nan=False)+'\n')
            raise
    h.HMatrixOperator._validate=gate
    try:
        with execution_scope(opts,limit_blas=True),compact_samples():
            solver.solve_monostatic_rcs_2d(s,[8.],list(range(361)),geometry_units='inches',material_base_dir=d,
                strict_quality_gate=True,compute_condition_number=True)
    except Finished:
        if variant in ('observe','strata','local'):
            balance.save(ROOT/'local'/('foil-'+variant)/'trace.json')
    else:raise AssertionError('assembly boundary was missed')

def analyze(op,records,rc,dest):
    b,=[x for x in op.far if x.row==140]
    assert (b.stop-b.start,len(b.columns))==(356,1069)
    rows=np.arange(b.start,b.stop)
    order=op.order[rows]
    scale=op.compression_rows[rows,None]*op.compression_columns[b.columns]
    out=dict(pol=op.oracle.pol,rank=int(b.rank),rows=len(rows),width=len(b.columns),
             norm=float(op.compression_norm),node=int(b.row),order=sha(order))
    op.verify_integrity('pre diagnostic')
    cols=np.arange(op.n)
    exact=[]
    block=b.values()
    rowdata=[]
    for start in range(0,len(rows),16):
        rr=rows[start:start+16]
        fetch=h._Fetcher(op.oracle,op.order,op.checkpoint,tail_rows=rr)
        ref,=fetch(rr,cols)
        exact.append(ref[:,b.columns])
        tail=fetch.tails[0]
        err=abs(ref-op._get_positions(rr,cols))
        phys=(err.sum(axis=1)+tail)/op.operator_norm
        scaled=((err*op.compression_columns).sum(axis=1)+tail*op.compression_columns.max())*op.compression_rows[rr]/op.compression_norm
        part=(err[:,b.columns]*op.compression_columns[b.columns]).sum(axis=1)*op.compression_rows[rr]/op.compression_norm
        rowdata.extend(zip(op.order[rr].tolist(),phys.tolist(),scaled.tolist(),part.tolist()))
    a=np.vstack(exact)
    op.verify_integrity('post diagnostic')
    stored=np.asarray(rowdata)
    assert np.isfinite(stored).all() and len(set(stored[:,0]))==356
    out.update(exact=sha(a),physical=float(stored[:,1].max()),scaled=float(stored[:,2].max()),
          ph_over=int(sum(stored[:,1]>1e-11)),sc_over=int(sum(stored[:,2]>1e-11)),
          part_peak=float(stored[:,3].max()),peak_dof=int(order[stored[:,2].argmax()]),
          remainder=float((stored[:,2]-stored[:,3]).max()))
    idx=np.where(order==10051)[0].item()
    out['witness']=rowdata[idx]
    (dest/(op.oracle.pol+'-rows.json')).write_text(json.dumps(rowdata,allow_nan=False)+'\n')
    matches=[]
    for u,v,l,r,t in records:
        if l.shape[1]==b.rank and np.allclose(r.T,b.u*op.compression_rows[rows,None],rtol=2.e-14,atol=0.) and np.allclose(l.T,b.v*op.compression_columns[b.columns],rtol=2.e-14,atol=0.):
            matches.append((u,v,t))
    out['matches']=len(matches)
    if len(matches)==1:
        u,v,t=matches[0]
        cross=(u@v).T
        out.update(input_rank=u.shape[1],basis=sha(u),coefficient=sha(v),cut=t)
        def test(delta):
            vals=abs(delta).sum(axis=1)/op.compression_norm
            return dict(peak=float(vals.max()),over=int(sum(vals>1e-11)),witness=float(vals[idx]))
        out['interpolation']=test(cross-a*scale)
        out['truncation']=test(cross-block*scale)
        out['oracle']=test((block-a)*scale)
        out['frozen']=[]
        for ratio in (1.,.1,.01,0.):
            left,right=rc(u,v,t*ratio)
            delta=(left@right).T-a*scale
            out['frozen'].append(dict(ratio=ratio,rank=left.shape[1],**test(delta)))
        np.savez(dest/(op.oracle.pol+'-private.npz'),u=u,v=v,ref=a,scale=scale,order=order)
    return out
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
