"""rows_over.py WORK CASE: which rows exceed 1e-12, in both of the product's scaled residual forms, for RC1 and the candidate."""
import sys,json,numpy as np
W,name=sys.argv[1:];o=dict(name=name)
for i in(0,1):
    A=np.load(f'{W}/{name}-rc1-dense-{i}-A.npy');b=np.load(f'{W}/{name}-rc1-dense-{i}.npz')['b'];r=abs(A).max(1);S=abs(A)/r[:,None];c=S.max(0);S/=c;ninf=S.sum(1).max();n1=S.sum(0).max()
    for t in('rc1','cand'):
        x=np.load(f'{W}/{name}-{t}-compressed-{i}.npz')['x'];R=abs(b-A@x)/r[:,None];q=ninf*(abs(x)*c[:,None]).max(0)+(abs(b)/r[:,None]).max(0);e=R/q
        o[f'{t}-{i}']=dict(max_form=float(e.max()),one_form=float((R.sum(0)/(n1*(abs(x)*c[:,None]).sum(0)+(abs(b)/r[:,None]).sum(0))).max()),columns_over=int((e.max(0)>1e-12).sum()),rows_over=np.flatnonzero(e.max(1)>1e-12).tolist(),n=len(A),row_scale_ratio=float(r[int(e.max(1).argmax())]/r.max()))
print(json.dumps(o))
