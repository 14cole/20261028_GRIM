"""Score archived complex fields; retain paths, measured mesh spreads and magnitudes."""
import argparse
import json
import os
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
data=root/'results'
def compare(a,b):
    with np.load(a) as x, np.load(b) as ref:
        for key in ('angles','angles_deg'):
            if key in x and key in ref:
                assert np.array_equal(x[key],ref[key])
        return {p:float(np.max(np.abs(x[p]-ref[p]))/np.max(np.abs(ref[p]))) for p in ('TE','TM')}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--claude',type=Path,default=Path(os.environ.get('CLAUDE_TREE',root.parent/'claude')))
    parser.add_argument('--nominal-reference',type=Path,default=root.parent/'references/results/twin-p3-h30-d15-r0.57-g2/fields.npz')
    a=parser.parse_args()
    s=a.claude/'audits/claude-2026-11-30/methods-survey/results/jobs'
    base03=s/'nystrom_twin_15_8_8.npz'
    base06=data/'ny-gap0.06-o8-d8-q32-stock.npz'
    narrow_ref=data/'gal-gap0.06-N28-d13-P3.npz'
    rows={}
    allfiles=list(data.glob('ny*.npz'))+list(s.glob('nystrom_twin_15*.npz'))+list(data.glob('gal*.npz'))
    for f in sorted(allfiles):
        narrow=f.name.startswith(('gal','ny-gap0.06-'))
        ref=narrow_ref if narrow else a.nominal_reference
        base=base06 if narrow else base03
        rec=json.loads(f.with_suffix('.json').read_text()) if f.with_suffix('.json').is_file() else {}
        rows[f.stem]=dict(reference=ref.parent.name+'/'+ref.name,err=compare(f,ref),
                        change_from_stock=compare(f,base),n=rec.get('n',rec.get('unknowns')),
                        wall_s=rec.get('wall_s'),peak_MiB=rec.get('peak_MiB',rec.get('peak_rss_mib')))
    pairs=[]
    for gap,specs in [(0.06,[('6','6','8','8'),('8','8','8','12'),('8','8','10','10')])]:
        for p0,d0,p1,d1 in specs:
            names=[f'ny-gap{gap}-o{o}-d{d}-q32-stock' for o,d in [(p0,d0),(p1,d1)]]
            if all((data/(name+'.npz')).is_file() for name in names):
                change=compare(data/(names[0]+'.npz'),data/(names[1]+'.npz'))
                err=rows[names[1]]['err']
                pairs.append(dict(coarse=names[0],fine=names[1],change=change,fine_error=err,error_over_change={p:err[p]/change[p] for p in ('TE','TM')}))
    summary=dict(metric='channelwise max(abs(candidate-reference))/max(abs(reference)) across 180 monostatic incidences',rows=rows,pairs=pairs)
    (root/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    for name,row in rows.items(): print(name,*(f'{v:.4g}' for v in row['err'].values()),'dTE',f"{row['change_from_stock']['TE']:.3g}")
    for pair in pairs: print(pair)
if __name__=='__main__':main()
