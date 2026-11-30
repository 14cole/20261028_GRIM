"""Score the locked ladder only after all prospective worker outcomes exist."""
import argparse, json
from pathlib import Path
import numpy as np
from candidate import POL,ANGLE
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('claude',type=Path);parser.add_argument('--skip-native',action='store_true');args=parser.parse_args()
source=args.claude.resolve()/'audits/claude-2026-11-30/frontier-review/results/t2'
rows=[]
folders=sorted((here/'results').glob('*'))
assert len(folders)==14 and all((d/'tree.json').exists() and (d/'candidate.json').exists() for d in folders)
def field(path):
    with np.load(path) as z:
        if 'angles' in z: np.testing.assert_array_equal(z['angles'],ANGLE)
        d={p:z[p] for p in POL}
        assert all(d[p].shape==(180,) and np.isfinite(d[p]).all() for p in POL)
        return d
def err(a,r): return {p:float(np.max(abs(a[p]-r[p]))/np.max(abs(r[p]))) for p in POL}
def name(ref_dir,case,ghz,setting): return ref_dir/f'mono_{case}_{ghz:g}_{setting}.npz'
for folder in folders:
    rec=json.loads((folder/'candidate.json').read_text())
    case,ghz,t=rec['case'],rec['GHz'],rec['target']
    finelevel='12_16' if name(source,case,ghz,'12_16').exists() else '10_14'
    selected=name(source,case,ghz,finelevel)
    ref=field(selected);spread=err(field(name(source,case,ghz,'8_12')),ref)
    timing=json.loads((folder/'tree.json').read_text())
    archived='1e-3' if t==.001 else '1e-4'
    ship_tag=f'ghost_{case}_{ghz:g}_{archived}'
    ship=json.loads((source/(ship_tag+'.json')).read_text())
    cost=json.loads((source/(ship_tag+'.tree.json')).read_text())
    row=dict(case=case,GHz=ghz,target=t,proposed=rec['proposed'],reason=rec.get('reason'),L=rec.get('L'),
             q=rec.get('order'),depth=rec.get('depth'),distinct=rec['distinct'],local_levels=len(rec['local_levels']),
             last_test=rec['gates'][-1] if rec['gates'] else None,reference=selected.name,
             reference_spread=spread,wall_s=timing['wall_s'],tree_MiB=timing['sampled_process_tree_MiB'],
             rss_self_MiB=rec['peak_worker_MiB'],cpu_s=rec['cpu_seconds'],shipping_wall_s=cost['wall_s'],
             shipping_tree_MiB=cost['tree_peak_mib'],shipping_refusal=ship.get('refusal'),shipping_record=ship_tag)
    if rec['proposed']:
        c=field(folder/'fields.npz')
        e=err(c,ref);row['error_vs_claude_mono']=e
        row['decision']='correct' if max(e.values())<=t else 'wrong'
        if not args.skip_native:
            directory=here/'native'
            finer=field(directory/f'{case}_{ghz:g}_h10_d10/fields.npz')
            coarser=field(directory/f'{case}_{ghz:g}_h6_d7/fields.npz')
            row.update(native_error=err(c,finer),native_spread=err(coarser,finer),claude_vs_native=err(ref,finer))
    else:row['decision']='refused'
    rows.append(row)
out=here/('summary-pre-native.json' if args.skip_native else 'summary.json')
out.write_text(json.dumps(rows,indent=2)+'\n')
for r in rows:
    print(r['case'],r['GHz'],r['target'],r['decision'],r['L'],r['q'],{k:float(format(v,'.4g')) for k,v in r.get('error_vs_claude_mono',{}).items()},round(r['wall_s'],2),round(r['tree_MiB']))
