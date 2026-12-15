"""Summarize the regression coverage: bitwise field comparisons between trees/flags. usage: cov67.py COV_DIR OUT.json"""
import json,glob,os,sys,hashlib,numpy as np
d,out=sys.argv[1:3]
cases=sorted({os.path.basename(p).split('__')[0] for p in glob.glob(d+'/*__main.json')})
tags=['main','p67','comb','main_both','comb_all','p67_abs']
def L(c,t):
    try: j=json.load(open('%s/%s__%s.json'%(d,c,t)))
    except Exception: return None,None
    try:
        z=np.load('%s/%s__%s.npz'%(d,c,t)); f=np.concatenate([np.asarray(z[k]).ravel() for k in sorted(z.files) if np.asarray(z[k]).dtype.kind=='c'])
    except Exception: f=None
    return j,f
rows=[]; n=dict(cases=len(cases),p67_eq_main=0,comb_eq_main=0,call_eq_mboth=0,pabs_eq_main=0,errors=0,used=[])
for c in cases:
    D={t:L(c,t) for t in tags}; r=dict(case=c)
    eq=lambda a,b: None if D[a][1] is None or D[b][1] is None else bool(D[a][1].shape==D[b][1].shape and np.array_equal(D[a][1],D[b][1]))
    rel=lambda a,b: None if D[a][1] is None or D[b][1] is None or D[a][1].shape!=D[b][1].shape else float(np.max(abs(D[a][1]-D[b][1]))/np.max(abs(D[b][1])))
    r.update(dofs=(D['main'][0] or {}).get('dofs'),p67_eq_main=eq('p67','main'),comb_eq_main=eq('comb','main'),call_eq_mboth=eq('comb_all','main_both'),pabs_eq_main=eq('p67_abs','main'),
             pabs_vs_main=rel('p67_abs','main'),call_vs_mboth=rel('comb_all','main_both'),
             used={t:(D[t][0] or {}).get('absorbing_used') for t in tags},gate={t:(D[t][0] or {}).get('gate') for t in tags},
             cond={t:(D[t][0] or {}).get('condition') for t in ('main','p67_abs')},err={t:(D[t][0] or {}).get('error') for t in tags if (D[t][0] or {'error':'missing'}).get('error')},
             same_err=len({str((D[t][0] or {'error':'missing'}).get('error'))[:80] for t in tags})==1)
    for k in ('p67_eq_main','comb_eq_main','call_eq_mboth','pabs_eq_main'): n[k]+=bool(r[k])
    n['errors']+=bool(r['err']); 
    if r['used']['p67_abs'] or r['used']['comb_all']: n['used'].append(c)
    rows.append(r)
json.dump(dict(summary=n,rows=rows),open(out,'w'),indent=1); print(n)
for r in rows:
    if not(r['p67_eq_main'] and r['comb_eq_main'] and r['call_eq_mboth'] and r['pabs_eq_main']): print({k:v for k,v in r.items() if k not in('gate',)})
