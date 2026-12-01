"""Rescore Claude 80a4d9a geometry/strip fields and an optional fresh placement-A result.

python cross.py <claude checkout>/audits/claude-2026-12-01/pr11-review/results <output directory>
"""
from pathlib import Path
import argparse
import json
import numpy as np
from statistics import median
from math import pi

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("results", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
r, root = args.results, args.output
root.mkdir(parents=True, exist_ok=True)
ref=lambda name:np.stack([np.load(r/(name+'.npz'))[p] for p in ("TE","TM")])
def err(a,b):
    return (np.max(abs(a-b),axis=1)/np.max(abs(b),axis=1)).tolist()
refined=ref('ref_gapped_8_10')
out={'ref_step':err(ref('ref_gapped_6_6'),refined)}
for tag,angle,x,y in [('O',0,0,0),('A',34,41.3,-27.9),('B',214,-3120,4975)]:
    K=2*pi*5e9/299792458
    indices=(np.arange(180)+(angle//2))%180
    phi=2*np.pi*indices/180
    correction=np.exp(-2j*K*(x*np.cos(phi)+y*np.sin(phi)))
    for variant in ['5_8','8_12','plain','auto']:
        if variant=='auto' and tag=='B':continue
        label=lambda w,t:f'gapped_{t}_{w}_{variant}' if variant not in ['plain','auto'] else f'{variant}_{t}_{w}'
        F=ref(label(tag,'pr11'))
        base=ref(label('O','pr11'))
        f0=F[:,indices]*correction
        v=out[f'{tag}_{variant}']={'rotation_error':err(f0,base)}
        if variant!='plain':v['nystrom_error']=err(f0, refined)
        if variant in ['auto','plain']:
            v['stock_same']=np.array_equal(F,ref(label(tag,'main')))
for name,P in [('gapped',r),('strips',r/'strips')]:
    out[name]={}
    for t in ['pr11','main']:
        items=[json.loads(p.read_text()) for p in sorted(P.glob(f't_{t}_*.tree.json'))]
        times=[i['wall_s'] for i in items]
        mem=[i['tree_peak_mib'] for i in items]
        out[name][t]={'times':times,'median':median(times),'rss_mib':mem,'median_rss_mib':median(mem)}
out['strips']['delta']=(np.array(out['strips']['pr11']['times']) - out['strips']['main']['times']).tolist()
out['strips']['field_error']=err(ref('strips/t_pr11_1'),ref('strips/fields_main'))
if (root/'fresh.json').exists():
    rec=json.loads((root/'fresh.json').read_text())
    out['fresh_record']=rec
    if rec['published']:
        f=np.stack([np.load(root/'fresh.npz')[p] for p in ('TE','TM')])
        out['fresh_vs_archive']=err(f,ref('gapped_pr11_A_5_8'))
print(json.dumps(out,indent=1))
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
