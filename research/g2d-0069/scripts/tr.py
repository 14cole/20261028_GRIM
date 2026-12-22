"""tr.py ROOT CASE GHZ OUT [POLICY THREADS GB]: 0068's driver with the condition stage split by call, direction and column count.
Wrappers only read clocks. Exclusive time per part; everything outside the parts is reported as other."""
import sys,time,json,os,collections
root,case,ghz,out=sys.argv[1:5];pol,th,gb=(sys.argv[5:8]+['automatic','1','7'][len(sys.argv[5:8]):])
os.makedirs(out,exist_ok=True);label=f'{root}-{case}-{ghz}-{pol}-{os.getpid()}'
sys.argv=['q/drive.py',root,case,ghz,out,label,pol,th,gb,'global']
sys.path.insert(0,'extra');sys.path.insert(0,'q')
import run,numpy as np
from ghost_backend.compressed import hmatrix as H,hmatrix_factor as HF,factor as F
REC=[];cur=None
def shape(a):
    d={}
    for nm,L in(('near',a.near),('far',a.far),('dfar',a.dense_far)):
        d[nm]=dict(rows=len(L),pieces=sum(len(r.ranges) for r in L),cols=int(sum(len(r.columns) for r in L)),MiB=round(sum(r.nbytes for r in L)/2**20,1),lowrank=sum(r.v is not None for r in L),Mentry=round(sum((r.stop-r.start)*len(r.columns) for r in L)/1e6,1),Gflop=round(8e-9*sum((r.stop-r.start)*len(r.columns)*(r.u.shape[1] if r.v is not None else 0) for r in L),1))
    return d
stack=[]
def part(name,fn,dirn=None):
    def g(*a,**k):
        if cur is None:return fn(*a,**k)
        nm=name if dirn is None else name+'/'+dirn(a,k)
        t=time.perf_counter();stack.append(0.)
        try:return fn(*a,**k)
        finally:
            e=time.perf_counter()-t;c=stack.pop();q=cur['parts'].setdefault(nm,[0,0.]);q[0]+=1;q[1]+=e-c
            if stack:stack[-1]+=e
    return g
tr=lambda i:lambda a,k:'NTH'[k['trans'] if 'trans' in k else (a[i] if len(a)>i else 0)]
O=H.HMatrixOperator;C=F.CompressedFactor;HMF=HF.HMatrixFactor
O.matmul=part('operator product',O.matmul,tr(2));O.equilibrate=part('equilibrate',O.equilibrate);O.balanced_scaling=part('balance',O.balanced_scaling)
from ghost_backend.compressed.inverse import CompressedSystem as CS
CS.apply=part('inverse apply',CS.apply,tr(3)) if 'apply' in CS.__dict__ else CS.apply
HMF._backward_errors=part('error norms',HMF._backward_errors);HMF.sampled_errors=part('sampled rows',HMF.sampled_errors)
C._gmres=part('gmres',C._gmres);C._upgrade_preconditioner=part('upgrade',C._upgrade_preconditioner)
C.inverse=part('solve other',C.inverse,tr(2))
_c=HMF._condition
def cond(self):
    global cur
    e0=dict(self.event);cur=dict(shape=shape(self.a),parts={},n=self.a.n,label=str(self.label),inv_MiB=round(self.factor.bytes/2**20,1) if self.factor is not None else None,inv_tol=self.tolerance);t=time.perf_counter()
    c0=time.process_time()
    try:return _c(self)
    finally:
        cur['total']=time.perf_counter()-t;cur['cpu']=time.process_time()-c0;cur['refinements']=self.event['refinement_steps']-e0['refinement_steps'];cur['cond']=self.diagnostics.get('condition_est');cur['method']=self.diagnostics.get('condition_method');REC.append(cur);cur=None
HMF._condition=cond
exec(compile(open('q/drive.py').read(),'q/drive.py','exec'))
json.dump(dict(root=root,case=case,ghz=ghz,n=doc['n'],backend=doc['backend'],stage=doc['stages'],seconds=doc['seconds'],peak=doc['peak'],cond=doc['condition'],fields=doc['fields'],rec=REC),open(f'{out}/{label}.trace','w'))
print(root,case,ghz,doc['n'],doc['backend'],'solve %.1f'%doc['seconds'],'cond %.2f'%doc['stages'].get('condition_estimation',0))
for r in REC:
    print('  op',r['n'],'total %.2f cpu %.2f'%(r['total'],r['cpu']),'refine',r['refinements'],'inv',r['inv_MiB'],r['shape'])
    for k,v in sorted(r['parts'].items(),key=lambda x:-x[1][1]):print('     %-22s %3d calls %.2f s'%(k,*v))
