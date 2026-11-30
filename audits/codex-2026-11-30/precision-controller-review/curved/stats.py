"""Aggregate scored comparisons and fresh process resource limits."""
import json
from collections import Counter
from statistics import median
from score import *

rows=json.loads((ROOT/'summary.json').read_text());summary={}
for s in N:
    for route,margin in [('stock',1),('research',1),('research',.8)]:
        selected=[r for r in rows if r['shape']==s and r['route']==route and r['guard']==margin]
        qual=[r for r in selected if r['returned']]; ranks=Counter(r['status'] for r in selected); relative=[max(r['errors'].values())/r['target'] for r in qual]; times=[r['complete_wall_s'] for r in selected]; rss=[r['peak_mib'] for r in selected]; rr=sorted([r['n'] for r in selected if r['status']=='refused']);
        if not times:continue
        summary[f'{s} {route} {margin:g}']=dict(counts=ranks,median_wall=median(times),range_wall=[min(times),max(times)],median_peak_mib=median(rss),max_peak_mib=max(rss),worst_of_target=max(relative,default=None),refusals_n=rr)
for s in N:
    stock={(r['n'],r['target']):r for r in rows if r['route']=='stock' and r['shape']==s}
    research={(r['n'],r['target']):r for r in rows if r['route']=='research' and r['shape']==s and r['guard']==1}; keys=stock.keys()&research.keys()
    if keys:summary[s+' paired']=dict(median_wall_ratio=median(research[k]['complete_wall_s']/stock[k]['complete_wall_s'] for k in keys),median_peak_ratio=median(research[k]['peak_mib']/stock[k]['peak_mib'] for k in keys),wall_sums=[sum(x[k]['complete_wall_s'] for k in keys) for x in [stock,research]])
    truth,unc,detail=references(s);summary[s+' references']=dict(empirical_envelope=unc,reference_details=detail)
(ROOT/'aggregated.json').write_text(json.dumps(summary,indent=1)+'\n');print(json.dumps(summary,indent=1))
