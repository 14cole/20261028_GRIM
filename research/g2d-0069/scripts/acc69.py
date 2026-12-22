import json,glob,os,csv,sys
import numpy as np
M={}
for f in glob.glob('acc/*.meta'):
    m=json.load(open(f));M[m['engine'],m['case'],m['policy']]=m
rep={}
for f in glob.glob('rep/*-compressed-1-*.json'):
    d=json.load(open(f));rep[d['arm'],d['case']]=d
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow('engine case n condition_compressed condition_dense condition_relative_difference field_worst field_misses_1e-10 columns same_mesh replay_fields_identical backward_errors_compressed backward_errors_dense'.split())
for (e,c,p),m in sorted(M.items()):
    if p!='compressed' or (e,c,'dense') not in M:continue
    d=M[e,c,'dense'];x,y=(np.load(f'acc/{e}-{c}-{q}.npy') for q in('compressed','dense'));r=abs(x-y)/abs(y).max(axis=0)
    s=lambda b:' '.join(f'{k}={v:.2e}' for k,v in sorted(b.items()))
    w.writerow([e,c,m['n'],repr(m['cond']),repr(d['cond']),'%.2e'%abs(m['cond']/d['cond']-1),'%.2e'%r.max(),int((r>1e-10).sum()),r.size,m['mesh']==d['mesh'],rep.get((e,c),{}).get('fields')==m['fields'],m['backend']+' '+s(m['backward']),d['backend']+' '+s(d['backward'])])
