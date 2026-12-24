"""audit.py WORK OUT.jsonl CASE ...: every run against RC1's exact dense matrix, on every row and column, and against the exact series."""
import json,sys,os,numpy as np
from pathlib import Path
from reference import exact
W=Path(sys.argv[1]);C=Path(__file__).parents[1]/'cases';lim=dict(field=1e-10,back=1e-12)
for name in sys.argv[3:]:
    load=lambda r:json.load(open(W/f'{name}-{r}.json'));runs=['rc1-dense','cand-dense','rc1-compressed','cand-compressed'];base=load(runs[0]);row=dict(name=name,runs={r:{k:v for k,v in load(r).items() if k!='name'} for r in runs})
    if base['status']=='refused':print(json.dumps(dict(row,audit='refused')),file=open(sys.argv[2],'a'));continue
    spec=json.load(open(C/(name+'.json')));Y={r:np.load(W/f'{name}-{r}.npy') for r in runs if load(r)['status']!='refused'};ref=Y[runs[0]];peak=abs(ref).max(0)
    e=None
    if 'bodies' in spec:
        for hi in(spec.get('extra',30)+14,20,12):
            with np.errstate(all='ignore'):e,e2=exact(spec,extra=hi),exact(spec,extra=hi-4)
            if np.isfinite(e).all() and np.isfinite(e2).all() and (abs(e-e2).max(0)/abs(e).max(0)).max()<1e-7:break
            e=None
    B={}
    for i in range(len(base['kinds'])):
        A=np.load(W/f'{name}-rc1-dense-{i}-A.npy');row0=abs(A).max(1);S=A/row0[:,None];col=abs(S).max(0);nA=abs(A).sum(1).max();nS=(abs(S)/col).sum(1).max();b0=np.load(W/f'{name}-rc1-dense-{i}.npz')['b']
        A2=np.load(W/f'{name}-cand-dense-{i}-A.npy');d=abs(A2-A);q=row.setdefault('entries',[]);q.append(dict(changed=float((d>0).mean()),worst_scaled=float((d/row0[:,None]/col).max()),inf=float(d.sum(1).max()/nA)))
        for r in Y:
            z=np.load(W/f'{name}-{r}-{i}.npz');x,b=z['x'],z['b'];assert abs(b-b0).max()<=1e-9*abs(b0).max(),r
            R=abs(b0-A@x);p=R.max(0)/(nA*abs(x).max(0)+abs(b0).max(0));s=(R/row0[:,None]).max(0)/(nS*(abs(x)*col[:,None]).max(0)+(abs(b0)/row0[:,None]).max(0));m=np.maximum(p,s);k=B.setdefault(r,dict(physical=0.,equilibrated=0.,columns=0,over=0));k['physical']=max(k['physical'],float(p.max()));k['equilibrated']=max(k['equilibrated'],float(s.max()));k['columns']+=len(m);k['over']+=int((m>lim['back']).sum())
    for r in Y:
        B[r]['vs_rc1_dense']=(abs(Y[r]-ref).max(0)/peak).tolist()
        if e is not None:B[r]['vs_series']=(abs(Y[r]-e).max(0)/abs(e).max(0)).tolist()
    row['audit']=B;print(json.dumps(row),file=open(sys.argv[2],'a'))
    g=lambda r,k:'%.1e'%(max(B[r][k]) if isinstance(B[r][k],list) else B[r][k]) if r in B and k in B[r] else '-'
    print('%-15s n %5s | field cd %s rc %s cc %s | back cd %s rc %s cc %s over %s | series rc1d %s cc %s | entries %s | kernels %s'%(name,base.get('n'),g('cand-dense','vs_rc1_dense'),g('rc1-compressed','vs_rc1_dense'),g('cand-compressed','vs_rc1_dense'),*(max(g(r,'physical'),g(r,'equilibrated'),key=float) for r in runs[1:]),[B[r]['over'] for r in B],g(runs[0],'vs_series'),g(runs[3],'vs_series'),['%.0e'%x['worst_scaled'] for x in row['entries']],load('cand-compressed')['kernels']),flush=True)
