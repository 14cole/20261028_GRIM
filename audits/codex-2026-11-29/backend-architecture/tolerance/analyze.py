"""Verify each archival match and report fresh timings at the same error targets."""
from pathlib import Path
import json
import numpy as np
from candidates import archive,refs,difference
p=Path(__file__).resolve().parent
result={}
for case in ('polygon','slot'):
    r=refs(case)
    checks=archive(case)
    output={}
    for tol in (4,5):
        threshold=10.**-tol
        target={}
        for method in ('ghost','ny'):
            arr=[]
            metrics=[]
            for rep in (1,2,3):
                file=p/'runs'/f'{case}-{tol}-{method}-{rep}'
                s=json.loads(file.with_suffix('.json').read_text())
                f=np.load(file.with_suffix('.npy')); assert f.shape==(360,)
                key=f"g{s['n']}" if method=='ghost' else f"p{s['n']}d{s['depth']}q24"
                assert difference(f,checks[key])<3.e-14
                assert np.array_equal(f,arr[0]) if arr else True
                errors={k:difference(f,v) for k,v in r.items()}
                assert max(errors.values())<threshold,(case,key,errors)
                metrics.append(s);arr.append(f)
            row=dict(key=key,dim=s['dim'],error=errors,cold_original_comparison=difference(arr[0],checks[key]))
            for key in ('numeric_s','file_to_field_s','peak_mib'):
                v=[s[key] for s in metrics]
                row[key]={'median':float(np.median(v)),'min':min(v),'max':max(v)}
            target[method]=row
        for name in ('numeric_s','file_to_field_s','peak_mib'):
            target[name+'_GHOST_over_Nystrom']=target['ghost'][name]['median']/target['ny'][name]['median']
        output[tol]=target
    result[case]=output
(p/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
for case,output in result.items():
 for tol,target in output.items():
    for method in ('ghost','ny'):
        v=target[method]
        print(case,tol,method,v['key'],v['dim'],v['error'],[(k,round(v[k]['median'],3)) for k in ('numeric_s','file_to_field_s','peak_mib')],flush=True)
    print('ratio',target['numeric_s_GHOST_over_Nystrom'])
