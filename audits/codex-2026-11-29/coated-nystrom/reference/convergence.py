"""Compute consecutive, peak-normalized complex-field changes without a continuum assumption."""
import argparse
import json
import re
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('results',type=Path)
p.add_argument('--output',type=Path)
args=p.parse_args()
def error(a,b):
    return float(np.max(abs(a-b))/np.max(abs(b)))
by_case={}
for name in ('regular32','asymmetric','near_gap'):
    meshes={}
    for f in args.results.glob(name+'_s*.npz'):
        stem=f.stem[len(name):]
        m=re.fullmatch(r'_s(\d+)(?:_p(\d+))?',stem)
        if m is None: continue
        sub=int(m[1]);order=int(m[2] or 1)
        with np.load(f) as z: fields={ch:z[ch] for ch in ['TE','TM']}
        report=json.loads(f.with_suffix('.json').read_text())
        meshes[order,sub]=(fields,report)
    by_case[name]={}
    for order in sorted(set(order for order,_ in meshes)):
        series=[]
        prev=None
        for o,sub in sorted(meshes):
            if o!=order: continue
            f,r=meshes[o,sub]
            row=dict(sub=sub,panels=r['actual_panels'],n=r['unknowns'],wall=r['seconds'],peak_mib=r['peak_rss_mib'])
            if prev is not None: row.update({pol:error(prev[pol],f[pol]) for pol in ['TE','TM']})
            series.append(row);prev=f
        by_case[name][f'P{order}']=series
    if any(o==2 for o,_ in meshes):
        best1=max(sub for o,sub in meshes if o==1)
        best2=max(sub for o,sub in meshes if o==2)
        a=meshes[1,best1][0];b=meshes[2,best2][0]
        by_case[name]['finest_P1_vs_P2']=dict(s1=best1,s2=best2,**{pol:error(a[pol],b[pol]) for pol in ['TE','TM']})
rep=json.dumps(by_case,indent=2)
if args.output:
    args.output.write_text(rep+'\n')
print(rep)
