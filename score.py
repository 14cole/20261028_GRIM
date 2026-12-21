"""Report the paired effect with equal family weights. Positive = more cost."""
import csv,json
from collections import defaultdict
from statistics import median
from pathlib import Path
out=Path('results')
def table(stem):
    return list(csv.DictReader((out/(stem+'.csv')).open()))
panel={v['key']:v['family'] for v in table('audits')if v['family']!='additional'}
assert len(panel)==16 and len(set(panel.values()))==8
def reduce_cases(vals):
    return median(median(vals[k] for k in vals if panel[k]==f)for f in set(panel[k] for k in vals))
def summarize():
    pairs=table('paired')
    result={}
    for arm in ['lean','adj']:
        raw={r['key']:r for r in pairs if r['group']=='far' and r['arm']==arm}
        assert raw.keys()==panel.keys()
        m={c:reduce_cases({k:float(r[c])for k,r in raw.items()})for c in ['wall','solver','assembly','factor','peak_MiB','queries','retained_MiB','rank']}
        vals={k:float(r['wall'])for k,r in raw.items()}
        m['families']={f:median(vals[k]for k in vals if panel[k]==f)for f in sorted(set(panel.values()))}
        m['without']={f:reduce_cases({k:v for k,v in vals.items()if panel[k]!=f})for f in sorted(set(panel.values()))}
        m['without_foil']=reduce_cases({k:v for k,v in vals.items()if k!='foil'})
        m['second_only']=reduce_cases({k:vals[k]for k in list(panel)[1::2]})
        m['faster_cases']=sum(t<0 for t in vals.values())
        m['wins']=sum(int(r['wins'])for r in raw.values())
        m['seconds']={a:sum(float(t['wall'])for t in table('timings') if t['group']=='far' and t['arm']==a)for a in ['base',arm]}
        result[arm]=m
    return result
if __name__=='__main__':
    info=summarize()
    (out/'families.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')
    print(json.dumps(info,indent=2))
