from pathlib import Path
import json
from statistics import median
import numpy as np
root=Path(__file__).resolve().parent
r=root/'results'; c=root.parent/'claude/audits/claude-2026-12-01/sparse-assembly/results'
def read(p):return json.loads(p.read_text())
def fields(a,b):
    with np.load(a) as x,np.load(b) as y:
        for z in (x,y):
            if 'angles' in z:np.testing.assert_array_equal(z['angles'],np.arange(0,360,2))
        return [float(max(abs(x[k]-y[k]))/max(abs(y[k]))) for k in ('TE','TM')]
out={}
for case in ('mixed','foil'):
    data={}
    for variant in ('stock','cross'):
        receipts=sorted(r.glob('*-'+case+'-'+variant+'.timing.json'))
        if not receipts:continue
        runs=[read(f) for f in receipts];labels=[f.name[:-12] for f in receipts]; rec=[read(r/(l+'.json')) for l in labels]
        if not all(v['ok'] for v in rec):
            data[variant]={'failed':labels};continue
        col=[]
        for a,b in zip(rec,runs):
            block=a['assemblies'][0]
            col.append(dict(wall=b['wall'],cpu=a['cpu'],rss=max(b['peak_tree_mib'],a['maxrss']),assemble=block['seconds'],fields=a['meta']['linear_backend']))
        t=rec[0]['assemblies'][0]['targets']
        data[variant]=dict(labels=labels,runs=col,wall=median(q['wall'] for q in col),cpu=median(q['cpu'] for q in col),rss=median(q['rss'] for q in col),assembly=median(q['assemble'] for q in col),per_pol=[dict(entries=u['entries'],dense=u['dense_lists'],lists=len(u['groups']),near_mib=u['near']/2**20,far_mib=u['far_bytes']/2**20,total_operator_mib=u['retained']/2**20,physical_gate=u['physical_gate'],scaled_gate=u['scaled_gate']) for u in t],N=rec[0]['assemblies'][0]['unknowns'], residual=rec[0]['meta']['residual_norm_max'])
    out[case]=data
    if not all(v in data and 'labels' in data[v] for v in ('stock','cross')):continue
    ship,cand=[r/(data[v]['labels'][0]+'.npz') for v in ('stock','cross')]
    data['field_cross_vs_stock']=fields(cand,ship)
    ext=(c/'time_mixed12_nested_1.npz') if case=='mixed' else (root.parent/'large/results/foil-dense.npz')
    data['external_comparison']={v:fields(f,ext) for v,f in [('stock',ship),('cross',cand)]}
    k0,k1=[read(r/(data[v]['labels'][0]+'.json'))['assemblies'][0]['targets'] for v in ('stock','cross')]
    compare=[]
    for st,cr in zip(k0,k1):
        assert set(st['groups'])==set(cr['groups'])
        kinds={}
        for key,x in st['groups'].items():
            y=cr['groups'][key];b=kinds.setdefault(f'{x["kind"]}->{y["kind"]}',[0,0,0]);b[0]+=1;b[1]+=x['retained'];b[2]+=y['retained']
        compare.append({k:[v[0],v[1]/2**20,v[2]/2**20] for k,v in kinds.items()})
    data['representation_changes']=compare
    if case=='mixed':
        arc={m:read(c/f'time_mixed12_{m}_1.json')['assemblies'][0] for m in ('nested','shipping')}
        for m,s in arc.items():data['original_'+m+'_near_and_far_mib']=[(n+f)/2**20 for n,f in zip(s['near_bytes'],s['far_bytes'])]
for k in ('mixed','foil'):
    dest=r/('audit-'+k+'.json')
    if dest.exists():out[k]['exhaustive']=read(dest)['assemblies'][0]['exhaustive']
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for k,v in out.items():
    print(k,{s:{n:v[s][n] for n in ('wall','cpu','rss','assembly','N')} for s in ('stock','cross') if s in v and 'wall' in v[s]},v.get('field_cross_vs_stock'),v.get('exhaustive'))
