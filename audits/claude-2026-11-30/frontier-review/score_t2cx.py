import json, os, numpy as np
R='results/t2'; X='results/t2cx'
def err(a,b): return float(np.max(np.abs(a-b))/np.max(np.abs(b)))
out={}
for c,g in [('rep3',5),('uniq3',5),('mix5',5),('near',5),('overlap',5),('cluster7',5),('cluster7',10)]:
    fine='12_16' if os.path.exists(f'{R}/mono_{c}_{g}_12_16.npz') else '10_14'
    if not os.path.exists(f'{R}/mono_{c}_{g}_{fine}.npz'): continue
    ref=np.load(f'{R}/mono_{c}_{g}_{fine}.npz'); lev=[]; prev=None; wall=0; mib=0
    for L,s in [(8,12),(12,24),(16,48)]:
        tag=f'{X}/{c}_{g}_l{L}_s{s}'; t=json.load(open(tag+'.tree.json')); wall+=t['wall_s']; mib=max(mib,t['tree_peak_mib'])
        if t['exit']: lev.append({'refused':open(tag+'.log').read().strip().splitlines()[-1]}); continue
        z=np.load(tag+'.npz'); j=json.load(open(tag+'.json'))
        d={'L':L,'sub':s,'err':{p:err(z[p],ref[p]) for p in ('TE','TM')},'local_s':j['local_s'],'cond':j['cond'],'wall':t['wall_s'],'cum_wall':wall}
        if prev is not None: d['change']={p:err(z[p],prev[p]) for p in ('TE','TM')}
        prev=z; lev.append(d)
    row={'levels':lev,'peak_mib':mib}
    for target in (1e-3,1e-4):
        pub=None
        for i,d in enumerate(lev):
            if 'change' in d and max(d['change'].values())<=target/2: pub=i; break
        row[f'{target:g}']={'published_level':pub,'err':None if pub is None else lev[pub]['err'],'wall':None if pub is None else lev[pub]['cum_wall']}
    out[f'{c}_{g}']=row
    print(c,g,fine)
    for d in lev: print('  ',{k:(v if not isinstance(v,dict) else {a:f'{b:.1e}' for a,b in v.items()}) for k,v in d.items() if k not in('cond',)})
    for t in ('0.001','0.0001'): print('   target',t,row[t]['published_level'],row[t]['err'],row[t]['wall'])
json.dump(out,open('results/t2cx_score.json','w'),indent=1)
