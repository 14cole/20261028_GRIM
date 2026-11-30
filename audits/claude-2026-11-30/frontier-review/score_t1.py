import json, os, numpy as np
R='results/t1'
def err(a,b): return float(np.max(np.abs(a-b))/np.max(np.abs(b)))
def L(t): 
    return np.load(f'{R}/{t}.npz') if os.path.exists(f'{R}/{t}.npz') and os.path.exists(f'{R}/{t}.json') else None
def cost(t): j=json.load(open(f'{R}/{t}.tree.json')); return round(j['wall_s'],2), round(j['tree_peak_mib'])
out={}
for n in ('3','star','near'):
    ref=L(f'ref_{n}_8_12'); row={'spread_vs_5_8':{p:err(L(f'ref_{n}_5_8')[p],ref[p]) for p in ('TE','TM')}}
    u=L(f'ref_{n}_u160')
    if u is not None and u.files: row['spread_vs_u160']={p:err(u[p],ref[p]) for p in ('TE','TM')}
    for a in ('standard','1e-3','1e-4'):
        z=L(f'auto_{n}_{a}'); j=json.load(open(f'{R}/auto_{n}_{a}.json'))
        row['auto_'+a]={'err':{p:err(z[p],ref[p]) for p in ('TE','TM')} if z.files else None,'refusal':j.get('refusal'),'change':j.get('change'),'degree':j.get('degree'),'unknowns':j.get('unknowns'),'cost':cost(f'auto_{n}_{a}')}
    out[n]=row; print(n,json.dumps(row,default=str)[:1500])
ref=L('ref_3_8_12'); g={}
for t in sorted(os.listdir(R)):
    if t.startswith('grid') and t.endswith('.npz'):
        z=np.load(f'{R}/{t}'); g[t[:-4]]={p:err(z[p],ref[p]) for p in ('TE','TM')}
pairs=[]
def pair(a,b,dim):
    A,B=L(a),L(b); ch={p:err(A[p],B[p]) for p in ('TE','TM')}
    pairs.append({'coarse':a,'fine':b,'dimension':dim,'change':ch,'fine_error':g[b],'ratio':{p:g[b][p]/ch[p] for p in ch}})
for h in (5,8):
    for l0,l1 in ((0,4),(4,8),(8,12)): pair(f'grid_3_{h}_{l0}_1_1',f'grid_3_{h}_{l1}_1_1','layers')
for l in (0,4,8,12): pair(f'grid_3_5_{l}_1_1',f'grid_3_8_{l}_1_1','element size')
pair('grid_3_5_8_1_1','grid_3_5_8_2_2','both faces'); pair('grid_3_5_8_2_2','grid_3_5_8_4_4','both faces')
pair('grid_3_5_8_1_1','grid_3_5_8_2_1','outer face only'); pair('grid_3_5_8_2_1','grid_3_5_8_4_1','outer face only')
for target in (1e-3,1e-4):
    for p in pairs: p[f'disguised_{target:g}']=[q for q in ('TE','TM') if p['change'][q]<=target and p['fine_error'][q]>target]
out['grid_errors']=g; out['pairs']=pairs
for k,v in g.items(): print(k,{a:f'{b:.1e}' for a,b in v.items()})
for p in pairs: print(p['dimension'],p['coarse'][7:],'->',p['fine'][7:],{a:f'{b:.1e}' for a,b in p['change'].items()},{a:f'{b:.1e}' for a,b in p['fine_error'].items()},{a:f'{b:.2f}' for a,b in p['ratio'].items()},p['disguised_0.001'],p['disguised_0.0001'])
json.dump(out,open('results/t1_score.json','w'),indent=1,default=str)
