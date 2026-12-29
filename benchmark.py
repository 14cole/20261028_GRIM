"""Experimental contrast subtraction. Same fixed polygon and same mesh on the two runs."""
from metrics import *
directions=[0.,9.,45.,60.,90.]
for name in ['ogive','flat']:
    first=np.array([b3(name,t)*.001 for t in directions])
    outputs={}
    for n in [-200,0,-80]:
        fields=[]
        counts=[]
        elapsed=0
        for d in [.001,0]:
            tag=f'time{name}_{d}_{n}'
            r=run(tag,body(name,d,n),bor,directions,workers=1)
            m=r['metadata']
            counts.append(m['per_frequency'][0]['mesh_elements_total'])
            elapsed+=read(tag)['seconds']
            fields.append(np.stack([field(r,p) for p in ('HH','VV')]))
            print(name,n,d,'elements',counts[-1],'operators',m['runtime_profile']['stage_seconds']['operators'],'peak RSS',m['runtime_profile'].get('sampled_peak_process_rss_bytes'))
            if not d: break
            print('unmodified',elapsed,'peak error vs first order',abs(fields[0]-first).max()/abs(first).max())
        if counts[0]==counts[1]:
            delta=fields[0]-fields[1]
            print('subtract vacuum',elapsed,'peak error vs first order',abs(delta-first).max()/abs(first).max(),'change',abs(fields[1]).max()/abs(first).max(), 'at 60',delta[:,3])
