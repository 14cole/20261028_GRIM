"""fault.py SPEC OUT: added after the freeze. Damage one far interaction and see whether the solver's own checks notice.

For random (target, source) boxes, the contribution of that one pair is scaled by 1+level in the operator the solver uses.
Reports the share of accepted solves and the field error against the undamaged operator."""
import sys,json
spec_path,out=sys.argv[1:3];sys.argv=['x',spec_path,'x']
import dissect,solve,backend,numpy as np
spec=json.load(open(spec_path));rng=np.random.default_rng(79);ang=np.arange(0,360,5.);doc=dict(name=spec['name'],trials=[])
class Damaged:
    """Undamaged operator plus level times the exact block of one box pair."""
    def __init__(self,op,i,j,block,level):self.__dict__.update(op=op,i=i,j=j,E=level*block)
    def __getattr__(self,k):return getattr(self.op,k)
    def __matmul__(self,x):y=np.array(self.op@x);y[self.i]+=self.E@x[self.j];return y
    def adjoint(self,x):y=np.array(self.op.adjoint(x));y[self.j]+=self.E.conj().T@x[self.i];return y
with solve.execution_scope(dict(solve.options('fmm',1,8.,spec.get('degree',1)),rhs_compression='off'),limit_blas=True):
    f=dissect.capture(solve.build(spec),spec['ghz'],'TE',spec.get('degree',1));o=f['oracle'];op=backend.FMMOperator(o,f['xy'],f['radius'],dict(backend.PROFILES['compact']),[],1)
    b=np.asarray(f['rhs'](ang),complex);fac=backend.FMMFactor(op);X=dissect.project(f,fac.solve(b),ang);peak=abs(X).max();t=op.tree
    size=t.stop-t.start;pairs=[(a,c) for a in t.far for c in t.far[a]]
    for level in(1e-3,1e-6,1e-9):
        for k in rng.choice(len(pairs),12,replace=False):
            a,c=pairs[k];i,j=t.order[t.start[a]:t.stop[a]],t.order[t.start[c]:t.stop[c]];r=dict(level=level,rows=len(i),columns=len(j),sampled_rows=int(np.isin(fac.sample,i).sum()))
            fac.a=Damaged(op,i,j,o.get(i,j),level)
            try:r.update(accepted=True,field_error=float(abs(dissect.project(f,fac.solve(b),ang)-X).max()/peak))
            except np.linalg.LinAlgError as e:r.update(accepted=False,reason=str(e)[:60])
            doc['trials'].append(r)
    doc['n']=op.n
json.dump(doc,open(out+'.json','w'))
for level in(1e-3,1e-6,1e-9):
    q=[r for r in doc['trials'] if r['level']==level];a=[r for r in q if r['accepted']];print(level,'accepted',len(a),'of',len(q),'worst accepted field error',max((r['field_error'] for r in a),default=None),'accepted with sampled rows',sum(r['sampled_rows']>0 for r in a))
