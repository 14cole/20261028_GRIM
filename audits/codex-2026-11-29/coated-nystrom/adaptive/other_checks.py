"""Summarize native I/O, reference error, failure controls and optional extended meshes."""
from pathlib import Path
import json
import numpy as np
p=Path(__file__).resolve().parent
def diff(a,b):return float(np.max(abs(a-b))/np.max(abs(b)))
d={}
for scene in ('asymmetric','near_gap'):
    recs=[json.loads(path.read_text()) for path in sorted((p/'native').glob(f'{scene}*/native.json'))]
    assert len(recs)==2
    d[scene]={k:float(np.median([r[k] for r in recs])) for k in
              ('file_to_grim_s','parse_and_convert_geo_s','selector_s','prepare_and_write_grim_s','adapter_and_diagnostic_io_s','peak_mib')}
neg={}
for case,refer in [('vacuum_core','ghost_core_evacuum_r1_s96_p2'),('dielectric_core','ghost_core_elossless_r1_s48_p2')]:
    ref=np.load(p.parent/'resonance'/'results'/(refer+'.npz'))
    for path in (p/'negative').glob(case+'*/record.json'):
        rec=json.loads(path.read_text())
        field=np.load(path.parent/'fields.npz')
        assert np.array_equal(field['angles_deg'],ref['angles_deg'])
        neg[path.parent.name]=dict(reference=refer,accepted=rec['accepted'],elapsed=rec['wall'],peak_mib=rec['peak_MiB'],levels=[])
        for i,level in enumerate(rec['levels']):
            neg[path.parent.name]['levels'].append(dict(unknowns=level['unknowns'],order=level['order'],depth=level['depth'],
                errors={k:diff(field[f'{i}_{k}'],ref[k]) for k in ('TE','TM')},est_cond={k:level['diagnostic'][k]['condition_estimate'] for k in ('TE','TM')},
                residual={k:level['diagnostic'][k]['max_relative_residual'] for k in ('TE','TM')},changes=level['change'],streak=level['streak']))
    extra=json.loads((p/'negative_tail'/(case+'.json')).read_text())
    neg[case+'_extra']=extra
matched={}
for f in sorted((p.parent/'shipping'/'matched').glob('*/record.json')):
    r=json.loads(f.read_text())
    matched[f.parent.name]={t:[v['sub'],v['cumulative_s'],v['peak_mib']] for t,v in r['accepted'].items()}
(p/'additional.json').write_text(json.dumps(dict(native=d,negative=neg,native_matched=matched),indent=2)+'\n')
print('Matched P2',matched)
print('Native',d)
for i,v in neg.items():
 if not i.endswith('_extra'):
  a=v['levels'][-1];print(i,a['residual'],a['est_cond'])
