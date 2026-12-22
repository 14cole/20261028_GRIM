"""rep.py ENGINE CASE GHZ POLICY THREADS GB REPS: isolated replay on the live operator of a normal solve.
ENGINE is a built overlay (stockx or sharedx). The old path is rebuilt from the untouched _absolute and balanced_scaling."""
import sys,time,json,os,copy,statistics as S
eng,case,ghz,pol,th,gb,reps=(sys.argv[1:]+['automatic','1','7','5'][len(sys.argv)-4:])[:7];reps=int(reps)
out='rep';os.makedirs(out,exist_ok=True);label=f'{eng}-{case}-{ghz}-{pol}-{th}-{os.getpid()}'
sys.argv=['q/drive.py',eng,case,ghz,out,label,pol,th,gb,'global'];sys.path.insert(0,'extra');sys.path.insert(0,'q')
import run,numpy as np
from ghost_backend.compressed import hmatrix_factor as HF,hmatrix as H
from ghost_backend.twod.formulations import combined_regions
R=[]
def old_eq(a):
    row=np.where(a.row_max>0,a.row_max,1.);_,_,sums,column=a._absolute(row[a.order])
    scale=np.empty(a.n);scale[a.order]=column;total=np.empty(a.n);total[a.order]=sums;scale=np.where(scale>0,scale,1.)
    return row,scale,float(np.max(total/scale))
def old(a,b):
    if b is None:return old_eq(a)
    r,c,_=old_eq(a);return a.balanced_scaling(r,c,b)
def new(a,b):
    a_s=a._sheet_scaling;a._sheet_scaling=None
    try:return a.equilibrate() if b is None else a.balanced_equilibration(b)
    finally:a._sheet_scaling=a_s
same=lambda x,y:all(np.array_equal(np.asarray(p),np.asarray(q)) for p,q in zip(x,y))
_c=HF.HMatrixFactor._condition
def cond(self):
    blocks=self.diagnostics.get('condition_balance_blocks');ev=copy.deepcopy(self.event);t=time.perf_counter();_c(self);full=time.perf_counter()-t
    est=self.diagnostics['condition_est'];after=copy.deepcopy(self.event);d=dict(self.diagnostics);T={'old':[],'new':[]};ok=True;first=None
    for i in range(reps):
        for k,f in ((('old',old),('new',new)) if i%2==0 else (('new',new),('old',old))):
            t=time.perf_counter();r=f(self.a,blocks);T[k].append(time.perf_counter()-t);first=first or r;ok&=same(first,r)
    # whole estimate through the old scaling path
    A=self.a;import types
    if blocks is not None:
        A.balanced_equilibration=lambda b:old(A,b);self.diagnostics['condition_balance_blocks']=blocks
    else:A.equilibrate=lambda:old_eq(A)
    try:_c(self);est_old=self.diagnostics['condition_est']
    finally:
        A.__dict__.pop('balanced_equilibration',None);A.__dict__.pop('equilibrate',None)
    self.diagnostics.clear();self.diagnostics.update(d);self.event.clear();self.event.update(after)
    R.append(dict(n=A.n,balanced=blocks is not None,starts=None if blocks is None else len(blocks),full=full,old=T['old'],new=T['new'],identical=ok,est=est,est_old=est_old,est_identical=est==est_old))
HF.HMatrixFactor._condition=cond
src=open('q/drive.py').read().replace("assert root in ('stock','shared')","").replace("root=='shared'","root.startswith('shared')")
exec(compile(src,'q/drive.py','exec'))
json.dump(dict(engine=eng,case=case,ghz=ghz,n=doc['n'],backend=doc['backend'],fields=doc['fields'],cond=doc['condition'],rec=R),open(f'{out}/{label}.rep','w'))
print(eng,case,ghz,pol,doc['n'],doc['backend'],doc['fields'][:10],'cond %.17g'%doc['condition'])
for r in R:print('   bal',r['balanced'],r['starts'],'old %.3f new %.3f ratio %.2f'%(S.median(r['old']),S.median(r['new']),S.median(r['new'])/S.median(r['old'])),'spread %.2f-%.2f'%(min(r['new'])/max(r['old']),max(r['new'])/min(r['old'])),'full %.2f'%r['full'],'scaling identical',r['identical'],'estimate identical',r['est_identical'],'%.6g'%r['est'])
