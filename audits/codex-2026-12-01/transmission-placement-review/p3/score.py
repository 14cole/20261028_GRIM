"""Rescore all output using independent volume and boundary fields."""
from pathlib import Path
import json
import numpy as np
p=Path(__file__).resolve().parent
res=p/'results';pol=('TE','TM')
def fields(path):
    with np.load(path) as f:
        if 'angles' in f:np.testing.assert_array_equal(f['angles'],np.arange(0.,360.,2.))
        a={k:f[k] for k in pol}
    assert all(np.isfinite(v).all() and v.shape==(180,) for v in a.values())
    return a
def delta(a,b):
    return {k:float(max(abs(a[k]-b[k]))/max(abs(b[k]))) for k in pol}
out={}
for name in ['step','slot']:
    vol=fields(res/(name+'-FEM-4-19-13.npz'));med=fields(res/(name+'-FEM-4-15-11.npz'))
    bd=fields(res/(name+'-1-rule-9-11-r0.npz'))
    alt=fields(res/(name+'-1-rule-8-12-r0.npz'))
    row=dict(volume_step=delta(med,vol),boundary_step=delta(alt,bd),two_code_spread=delta(vol,bd),jobs={})
    assert max(row['two_code_spread'].values())<2e-5
    for f in sorted(res.glob(name+'-*.host.json')):
        tag=f.name.removesuffix('.host.json');job=json.loads((res/(tag+'.json')).read_text())
        rec=dict(returned=job['computed'],wall_s=json.loads(f.read_text())['seconds'],mib=job['peak_mib'])
        if job['computed']:
            a=fields(res/(tag+'.npz')); eb=delta(a,bd);ev=delta(a,vol)
            rec.update(panels=job['panels'],unknowns=job['unknowns'],vs_volume=ev,vs_boundary=eb,passes={str(t):max(*ev.values(),*eb.values())<=t for t in (.001,.0001,.00001)})
        else:rec['reason']=job['reason']
        row['jobs'][tag]=rec
    base=fields(res/(name+'-1-rule-5-8-r0.npz'));can=fields(res/(name+'-4-canonical-5-8-r0.npz'))
    assert all(np.array_equal(base[k],can[k]) for k in pol)
    proto=json.loads((res/(name+'-multi-ladder.json')).read_text())
    levels={}
    with np.load(res/(name+'-multi-ladder.npz')) as f:
        for i in range(len(proto['levels'])):
            ff={k:f[str(i)+'_'+k] for k in pol};levels[str(i)]=dict(vs_volume=delta(ff,vol),vs_boundary=delta(ff,bd))
    row['probe_free']=dict(guard=proto['guard'],published_levels=proto['accepted'],levels=levels)
    out[name]=row
(p/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for case,v in out.items():
    print(case,'ref',v['two_code_spread'],'prototype',v['probe_free'])
    for tag,j in v['jobs'].items():
        if tag.endswith('r1'):continue
        print(tag,j.get('panels'),round(j['wall_s'],2),j.get('vs_volume'),round(j['mib']))
