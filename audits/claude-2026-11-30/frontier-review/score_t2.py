import json, glob, os, sys
import numpy as np
R='results/t2'
def err(a,b): return float(np.max(np.abs(a-b))/np.max(np.abs(b)))
cases=[('rep3',5),('uniq3',5),('mix5',5),('near',5),('overlap',5),('cluster7',5),('cluster7',10)]
out={}
for c,g in cases:
    fine='12_16' if os.path.exists(f'{R}/mono_{c}_{g}_12_16.npz') else '10_14'
    if not os.path.exists(f'{R}/mono_{c}_{g}_{fine}.npz'): continue
    ref=np.load(f'{R}/mono_{c}_{g}_{fine}.npz'); r2=np.load(f'{R}/mono_{c}_{g}_8_12.npz')
    spread={p:err(r2[p],ref[p]) for p in ('TE','TM')}
    row={'spread':spread,'ref_tree':json.load(open(f'{R}/mono_{c}_{g}_{fine}.tree.json')),'ref_level':fine}
    for f in sorted(glob.glob(f'{R}/*_{c}_{g}_*.json')):
        tag=os.path.basename(f)[:-5]
        if tag.endswith('.tree') or tag.startswith('mono'): continue
        j=json.load(open(f)); t=json.load(open(f[:-5]+'.tree.json'))
        e={}
        if os.path.exists(f[:-5]+'.npz'):
            z=np.load(f[:-5]+'.npz')
            for k in z.files:
                p=k.split('_')[-1] if '_' in k else k
                if p in ('TE','TM'): e[k]=err(z[k],ref[p])
        row[tag]={'err':e,'wall':t['wall_s'],'mib':t['tree_peak_mib'],'exit':t['exit'],
                  **{k:j.get(k) for k in ('published_level','retries','refusal','levels')}}
    out[f'{c}_{g}']=row
json.dump(out,open('results/t2_score.json','w'),indent=1)
for k,row in out.items():
    print(k,'spread',{p:f'{v:.1e}' for p,v in row['spread'].items()},'ref',row['ref_tree']['wall_s'],row['ref_tree']['tree_peak_mib'])
    for t,v in row.items():
        if t in('spread','ref_tree','ref_level'): continue
        print('  ',t,'pub',v['published_level'],'retry',v['retries'],'ref',v['refusal'],f"{v['wall']:.1f}s {v['mib']:.0f}MiB",{a:f'{b:.1e}' for a,b in v['err'].items()})
