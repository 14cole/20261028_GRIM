"""Research-only measurements on the two reviewed overlays."""
import sys, json, os, time
import numpy as np
class StopProbe(BaseException): pass
def install(hm, tag):
    start=time.process_time()
    f=open(tag+'.jsonl','x',buffering=1)
    def emit(phase, **data):
        print(json.dumps(dict(p=phase, cpu=round(time.process_time()-start,4), **data), default=lambda x:x.item(),separators=(',',':')), file=f)
    sample=hm._sample
    def sample_log(oracle,targets,count,**kw):
        r=sample(oracle,targets,count,**kw)
        if not kw.get('validation'):
            for t in targets:
                s=t.sample_rows
                emit('cal',n=t.n,calibration=t.compression_norm, tolerance=t.tolerance,
                     weight=[np.percentile(x,[0,25,50,75,100]).tolist() for x in (t.compression_rows,t.compression_columns)],
                     site=np.bincount(t.order[s]*4//t.n,minlength=4).tolist(),
                     calibration_max=t.sample_norm.max(),sampled=len(s))
            if os.environ.get('MEASURE')=='scale': raise StopProbe()
        return r
    hm._sample=sample_log
    old=hm.cross_approximation
    lead=hm._leading_columns
    def leading(*args,**kw):
        v=lead(*args,**kw)
        caller=sys._getframe(1).f_locals
        passes.append([len(caller['index']),len(v),float(caller['factor'])])
        return v
    hm._leading_columns=leading
    passes=[]
    def cross(*args,**kw):
        z=sys._getframe(1).f_locals
        passes.clear()
        a,b,k=z['a'],z['b'],z['k']
        m,w=z['m'],z['w']
        c=z['columns']
        order=z['order']
        def groups(x):
            return np.bincount(x*4//len(order),minlength=4).tolist()
        factors,estimate=old(*args,**kw)
        emit('cross',k=k,shape=[m,w],rows=groups(order[a:b]),cols=groups(order[c]),guess=z['guess'],
             tol=z['fit_tolerances'],passes=passes,estimate=estimate,ranks=[u.shape[1] for u,v in factors],q=z['fetch'].entries)
        return factors,estimate
    hm.cross_approximation=cross
    exact=hm._compress_exact_list
    def direct(*args,**kw):
        r=exact(*args,**kw)
        z=sys._getframe(1).f_locals
        emit('exact',k=z['k'],shape=[z['m'],z['w']],guess=z['guess'],rank=r[0].shape[1] if r[1] is not None else 0,q=z['fetch'].entries)
        return r
    hm._compress_exact_list=direct
    validate=hm.HMatrixOperator._validate
    def checked(self):
        try:r=validate(self)
        except hm.HMatrixRejected as e:
            emit('rejected',msg=str(e),relative=self.sampled_row_error,scaled=self.scaled_sampled_row_error,calibration=self.compression_norm,full=self.operator_norm)
            if os.environ.get('MEASURE')=='build': raise StopProbe()
            raise
        emit('accepted',relative=self.sampled_row_error,scaled=self.scaled_sampled_row_error,calibration=self.compression_norm,full=self.operator_norm)
        return r
    hm.HMatrixOperator._validate=checked
    orig=hm._assemble
    def build(oracle,targets):
        emit('begin',count=len(targets))
        if os.environ.get('MEASURE')=='layout':
            from coverage_fit import choices
            first=targets[0]
            t=first.tree
            leaves=np.flatnonzero(t.left<0)
            mid=(t.start[leaves]+t.stop[leaves])//2
            adj,old,alt,used=choices(first,mid,leaves)
            assert len(np.unique(adj))==len(adj) and (adj>=t.start[leaves]).all() and (adj<t.stop[leaves]).all()
            emit('layout',n=first.n,leaves=len(leaves),old=old.tolist(),alt=alt.tolist(),changed=bool(used))
            raise StopProbe()
        r=orig(oracle,targets)
        emit('end',q=targets[0].fetch_entries)
        if os.environ.get('MEASURE')=='build':raise StopProbe()
        return r
    hm._assemble=build
