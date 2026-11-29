"""Read raw 15 GHz fields, scoring each run against the same fine GHOST P3 reference."""
import json
from pathlib import Path
from statistics import median
import numpy as np
root=Path(__file__).resolve().parent/'runs'
channels=('TE','TM')
def differences(fields, truth):
    output={}
    for pol in channels:
        x=fields[pol]
        y=truth[pol]
        assert x.shape == y.shape == (180,)
        output[pol]=float(np.max(abs(x-y))/np.max(abs(y)))
    return output
with np.load(root/'asymmetric_s72_p3.npz') as data:
    refs={p:data[p].copy() for p in channels}
results={'reference_comparisons':{},'candidate':{},'shipping':{}}
for level in ('asymmetric_s32','asymmetric_s64','asymmetric_s32_p2','asymmetric_s64_p2','asymmetric_s48_p3'):
    with np.load(root/f'{level}.npz') as a:
        results['reference_comparisons'][level]=differences(a,refs)
for f in sorted(root.glob('candidate-*/record.json')):
    rec=json.loads(f.read_text()); idx=len(rec['levels'])-1
    with np.load(f.parent/'fields.npz') as a:
        vals={p:a[f'{idx}_{p}'] for p in channels}
    results['candidate'][f.parent.name]={'status':rec['status'],'wall':rec['wall'],'rss':rec['peak_MiB'],'levels':idx+1,'n':rec['levels'][-1]['unknowns'],'errors':differences(vals,refs)}
for f in sorted(root.glob('asymmetric_*_180_r*.json')):
    row=json.loads(f.read_text())
    result={'success':row['success'],'peak':row['peak_rss_mib'],'seconds':row['wall_s']}
    if row['success']:
        with np.load(f.with_suffix('.npz')) as a:result['errors']=differences(a,refs)
    else:result['failure']=row['error']
    results['shipping'][f.stem]=result
files={}
for route in ('dense','compressed','1e-3','1e-4'):
    secs=[];rss=[]
    for repeat in (3,4):
        if route in ('dense','compressed'):
            row=results['shipping'][f'asymmetric_{route}_180_r{repeat}']
            assert row['success']
            secs.append(row['seconds']);rss.append(row['peak'])
        else:
            doc=json.loads((root/f'file-{route}-r{repeat}'/'native.json').read_text())
            assert doc['serialized_fields_bit_equal'] and doc['all_levels_bit_equal_to_inner']
            secs.append(doc['file_to_grim_s']);rss.append(doc['peak_mib'])
    files[route]={'wall':secs,'rss':rss,'median_wall':median(secs),'median_rss':median(rss)}
results['interleaved_file_to_file']=files
print(json.dumps(results,indent=2,allow_nan=False))
