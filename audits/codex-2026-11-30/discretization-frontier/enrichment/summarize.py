"""Recompute the published errors from the archived complex fields."""
import argparse,json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
out=root/'results'
def read(name):
    with np.load(out/(name+'.npz')) as z:
        return z['field'],z['angles_rad']
def error(name,reference):
    f,angles=read(name);r,angles2=read(reference)
    np.testing.assert_array_equal(angles,angles2)
    diff=np.abs(f-r); relative=diff/np.abs(r)
    return dict(peak=float(max(diff)/max(abs(r))),per_view=float(max(relative)),
                worst_peak_deg=float(np.rad2deg(angles[np.argmax(diff)])),
                worst_relative_deg=float(np.rad2deg(angles[np.argmax(relative)])))
def timing(records):
    return {prop:float(np.median([json.loads(p.read_text())[prop] for p in records])) for prop in
     ('geometry_read_to_field_export_s','process_launch_to_exit_s','peak_rss_MiB')}
result={'single':{},'transfer':{}}
for k in (8,32,96,192,500,960):
    row={}
    for name in ('n100','n110','n130','reference','hna','hna-low','no-po','po','polynomial-po'):
        key=f'k{k}-{name}'
        first=out/(key+'-1.npz')
        if first.exists():
            records=sorted(out.glob(key+'-[1-9].json'))
            row[name]={**error(key+'-1',f'k{k}-independent-1'),**timing(records),'runs':len(records)}
    result['single'][k]=row
for shape in ('collinear','parallel'):
    for k in (32,96,192):
        base=f'{shape}-k{k}'
        ref=base+'-reference'
        if not(out/(ref+'.npz')).exists():continue
        row={}
        for name in ('checkref','n110','hna'):
            key=base+'-'+name
            if (out/(key+'.npz')).exists():
                row[name]={**error(key,ref),**timing([out/(key+'.json')])}
        result['transfer'][base]=row
result['matched']={}
for k in (192,500,960):
    pair={}
    for name in ('reduced','ordinary'):
        key=f'matched-{k}-{name}'
        records=sorted(out.glob(key+'-[1-9].json'))
        if records:
            pair[name]={**error(key+'-1',f'k{k}-independent-1'),**timing(records),'runs':len(records)}
    result['matched'][k]=pair
result['rectangle']={}
for k in (8,32,64,128):
    row={}
    base=f'rectangle-k{k}'
    for method in ('checkref','hna','higher','ordinary-short','ordinary-medium','ordinary-long','ordinary-extra'):
        key=base+'-'+method
        if (out/(key+'.npz')).exists():
            rec=json.loads((out/(key+'.json')).read_text())
            row[method]={**error(key,base+'-reference'),**timing([out/(key+'.json')]),
                         'dofs':rec['dofs'],'rank':rec['rank'],'condition':rec['condition']}
    if (out/(base+'-ghost.json')).exists():
        row['GHOST']=json.loads((out/(base+'-ghost.json')).read_text())
    result['rectangle'][k]=row
(root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
for k,v in result['single'].items():
    print(k,end=' ')
    for key in ('hna','n110','reference'):
        if key not in v:continue
        row=v[key]
        print(key,*(round(row[n],5) for n in ('geometry_read_to_field_export_s','process_launch_to_exit_s','peak_rss_MiB')),f"{row['peak']:.2g}",f"{row['per_view']:.3g}",end=' | ')
    print()
for key,v in result['transfer'].items():
    print(key,[(k,round(d['peak'],7),round(d['per_view'],5)) for k,d in v.items()])
