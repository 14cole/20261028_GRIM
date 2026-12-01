"""Summarize prespecified sampled-column rules against exhaustive list truth."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
rows=[]
for f in sorted((root/'results').glob('*.screen.json')):
    d=json.loads(f.read_text())
    for width in ('8','32'):
        for check in ('partial','extrapolated'):
            fresh_match=True
            true_bad=[]; flagged=[]; false=[]; missed=[]
            ratios=[]
            for li in d['lists']:
                actual=max(li['truth'])>1
                # A different BLAS/thread setting can perturb very small residuals.
                if 'fresh_truth' in li and (max(li['fresh_truth'])>1)!=actual:fresh_match=False
                mx=max(li['gates'][width][check]);off=mx>1
                if actual:true_bad.append(li['cluster'])
                if off:flagged.append(li['cluster'])
                if off and not actual:false.append(li['cluster'])
                if actual and not off:missed.append(li['cluster'])
                if actual:ratios.append([li['cluster'],mx,max(li['truth']),max(li.get('fresh_truth',li['truth']))])
            row=dict(fixture=d['fixture'],ghz=d['ghz'],method=d['strategy'],width=int(width),check=check,entries=d['charge'][width],fraction=d['charge'][width]/d['shipping_coefficients'],total=len(d['lists']),bad=true_bad,flagged=flagged,false=false,missed=missed,sampled_and_archived_decisions_match=fresh_match,selected_faults=ratios)
            rows.append(row); print(d['fixture'],d['ghz'],d['strategy'],width,check,round(row['fraction']*100,3),true_bad,flagged,missed,false)
(root/'results/summary.json').write_text(json.dumps(rows,indent=2)+'\n')
