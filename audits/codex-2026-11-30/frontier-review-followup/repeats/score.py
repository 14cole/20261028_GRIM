"""Rescore the original 180-view complex fields, raw CPU/wall/RSS and discrete publication."""
from pathlib import Path
import json
import numpy as np
from array_geometry import parse_literal
here=Path(__file__).resolve().parent
root=here/'results'
cases={}
for case in ['repeat20','distinct20']:
    polys=parse_literal((here/'inputs'/f'{case}.geo').read_text())
    centers=[(p.max(0)+p.min(0))/2 for p in polys]
    radii=[np.linalg.norm(p-c,axis=1).max() for p,c in zip(polys,centers)]
    dkmin=min(np.linalg.norm(c-centers[j])-radii[i]-radii[j] for i,c in enumerate(centers) for j in range(i))
    outlines=[np.round(p-c,12).tobytes() for p,c in zip(polys,centers)]
    s={'unique_translated_outlines':len(set(outlines)),'total_components':len(polys),'map_disk_separation_min_m':dkmin,
       'physical_excursion_m':np.ptp(np.vstack(polys),axis=0).tolist(),'jobs':{}}
    assert len(set(outlines))==(1 if case=='repeat20' else 20)
    rpath=root/f'{case}-ref3-ref.npz'
    s['reference_file']=rpath.name
    def fields(path):
        with np.load(path) as z:
            assert np.array_equal(z['angles'],np.arange(0,360,2))
            a={p:z[p] for p in ('TE','TM')}
            assert all(x.shape==(180,) and np.iscomplexobj(x) and np.isfinite(x).all() for x in a.values())
            return a
    def cmp(a,b):
        return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in a}
    ref=fields(rpath) if rpath.exists() else None
    for h in sorted(root.glob(case+'-*.host.json')):
        recp=h.name.replace('.host.json','.json')
        meta=json.loads((root/recp).read_text());host=json.loads(h.read_text())
        entry=dict(wall=host['launch_to_exit'],cpu=meta.get('cpu_s'),peak_MiB=host['process_tree_peak_MiB'],ok=meta['published'],
                   levels=meta.get('levels'),reason=meta.get('reason') or meta.get('traceback'),affinity=host['affinity'])
        if ref and entry['ok']:
            a=fields(root/recp.replace('.json','.npz'));entry['error']=cmp(a,ref)
        s['jobs'][recp.removeprefix(case+'-').removesuffix('.json')]=entry
    med={}
    for method in ['maps','maps6','shipping','shipping20']:
        sel=[x for k,x in s['jobs'].items() if k.startswith(method+'-r') and k.rsplit('-',1)[-1] in ('r1','r2','r3')]
        if sel:med[method]={m:float(np.median([v[m] for v in sel])) for m in ('wall','cpu','peak_MiB')}
    s['benchmark_medians']=med
    cases[case]=s
    print(case,'different',len(set(outlines)),'min disk gap mm',dkmin*1000)
    for name,r in s['jobs'].items():
        print('  ',name,r['ok'],round(r['wall'],2),round(r['peak_MiB'],1),r.get('error'))
(here/'summary.json').write_text(json.dumps(cases,indent=2)+'\n')
