"""Score original complex fields over all angles against independent mesh families."""
from pathlib import Path
import json
import numpy as np
from collections import Counter

root=Path(__file__).resolve().parent
def fields(f):
    with np.load(f,allow_pickle=False) as z:
        assert np.array_equal(z['azimuths'],np.arange(0,360,2))
        return z['rcs_complex'][:,0,0,:]
def err(x,y):
    return (np.max(abs(x-y),axis=0)/np.max(abs(y),axis=0)).tolist()
out={}
for ref in sorted((root/'results').glob('w*_p3_ref96.grim')):
    pre=ref.name.split('_p3_')[0]
    available={}
    for qual in ('p3_ref96','p2_ref96','p3_ref160','p2_ref160','p3_raw192','p3_raw96','p3_raw48','p3_ref48'):
        f=ref.with_name(pre+'_'+qual+'.grim')
        if f.exists():available[qual]=fields(f)
    choice='p3_ref160' if 'p3_ref160' in available else 'p3_ref96'
    primary=available[choice]
    convergence={}
    if all(k in available for k in ['p3_raw192','p3_raw96','p3_raw48']):
        exponent=min(json.loads(ref.with_suffix('.json').read_text())['lambda_local'])
        h1,h2,h4=[available['p3_raw'+str(i)] for i in [48,96,192]]
        observed=np.log2(np.max(abs(h1-h2),axis=0)/np.max(abs(h2-h4),axis=0))
        predicted=2*exponent
        h0=h4+(h4-h2)/(2**predicted-1.)
        convergence=dict(local_min_lambda=exponent,measured_field_rate=observed.tolist(),
                         predicted_symmetric_galerkin_rate=predicted)
        available['raw_extrapolated']=h0
    columns={}
    for f in sorted(ref.parent.glob(pre+'*.json')):
        key=f.stem[len(pre)+1:]
        row=json.loads(f.read_text())
        if row['status'] != 'pass':
            columns[key]={'status':row['status'],'reason':row.get('error',row.get('exit'))}
            continue
        current=fields(f.with_suffix('.grim'))
        info=row['metadata'];q=info['quality_gate']
        values={ch:quality['values']['condition_est_max'] for ch,quality in q['channels'].items()}
        columns[key]=dict(status=row['status'],seconds=row['seconds'],rss_mib=row['fresh_peak_mib'],
             panels=info['panel_count'],n=info['dense_largest_system'],error=err(current,primary),
             ref_errors={k:err(current,v) for k,v in available.items()},conditions=values,
             min_input_panel_m=row['min_length'],input_stretch=row['input_max_min_panel'])
    out[pre]={'primary':choice,'reference_disagreements':{k:err(v,primary) for k,v in available.items()},
              'uniform_convergence':convergence,'cases':columns}
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for k,d in out.items():
    print(k,d['primary'],'controls',d['reference_disagreements'])
    for i in [1,2,3]:
        print(i,' '.join(f"{n[3:]} {max(v['error']):.1e}" if v['status']=='pass' else f'{n[3:]} FAIL' for n,v in d['cases'].items() if n.startswith(f'p{i}_') and not any(e in n for e in ('ref','raw'))))
