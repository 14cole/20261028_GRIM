"""Recompute native P1 output errors, same-panel P2 changes and gate estimates."""
from pathlib import Path
import json
import numpy as np

ROOT=Path(__file__).resolve().parent
POLS=('TE','TM')
def fields(path):
    with np.load(path) as z:
        if path.suffix=='.grim':
            assert np.array_equal(z['azimuths'],np.arange(0,360,2))
            return dict(zip(POLS,z['rcs_complex'][:,0,0,:].T))
        assert np.array_equal(z['angles'],np.arange(0,360,2))
        return {p:z[p] for p in POLS}
def error(a,b):
    return {p:float(np.max(np.abs(a[p]-b[p]))/np.max(np.abs(b[p]))) for p in POLS}
def sources(shape):
    if shape=='kite':
        return [ROOT/'references'/f'w35_4.2_p3_{v}.grim' for v in ['deeper','ref160','ref96']]
    return [ROOT/'results'/f'{shape}-n{n}-0-main-p{p}'/'reference.npz' for n,p in [(92,3),(92,2),(64,3)]]
def classify(err,unc,t):
    if max(err[p]-unc[p] for p in POLS)>t:return 'outside'
    if max(err[p]+unc[p] for p in POLS)<t:return 'inside'
    return 'borderline'
def main():
    refs={};spread={}
    for shape in ['kite','axis','notch']:
        refs[shape]=[fields(f) for f in sources(shape)]
        spread[shape]={p:max(error(z,refs[shape][0])[p] for z in refs[shape][1:]) for p in POLS}
    # Design the frequency sweep references independently of either P1 mesh.
    for primary in sorted((ROOT/'results').glob('fs-*-ref144/reference.npz')):
        prefix='-'.join(primary.parent.name.split('-')[:2]); paths=[primary,ROOT/'results'/f'{prefix}-ref96'/'reference.npz']
        alt=ROOT/'results'/f'{prefix}-ref144p2'/'reference.npz'
        if alt.is_file(): paths.append(alt)
        refs[prefix]=[fields(p) for p in paths if p.is_file()]
        spread[prefix]={p:max(error(z,refs[prefix][0])[p] for z in refs[prefix][1:]) for p in POLS}
    rows=[]
    for d in sorted((ROOT/'results').iterdir()):
        rp=d/'record.json';hp=d/'host.json'
        if not rp.is_file():
            if hp.is_file():rows.append(dict(label=d.name,status='timeout' if json.loads(hp.read_text())['timeout'] else 'unfinished',host=json.loads(hp.read_text())))
            continue
        r=json.loads(rp.read_text());t=r['policy']['complex_max_limit'];shape=r['shape']
        key='-'.join(d.name.split('-')[:2]) if d.name.startswith('fs-') else shape
        if key not in refs:continue
        truth=refs[key][0]
        row=dict(label=d.name,status=r['public_status'],shape=shape,t=t,n=r['count'],policy=r['policy'],reference_spread=spread[key],seconds=r.get('public_wall_s'),peak_mib=r.get('max_rss_mib'),phase_panels=[p['panels'] for p in r['phases']])
        if hp.is_file():row['host']=json.loads(hp.read_text())
        if r['gates']:
            row['max_gate_deltas']=[g['complex_max_normalized'] for g in r['gates']]
            row['six_limits_pass_offline']=len(r['gates'])==2 and all(g[m]<=c*t for g in r['gates'] for m,c in [('complex_max_normalized',1),('complex_rms_normalized',.5),('rms_db',20),('max_abs_db',100),('phase_rms_deg',200),('phase_max_deg',1000)])
        if (d/'published.npz').exists():
            a=fields(d/'published.npz');row.update(error=error(a,truth),validation=classify(error(a,truth),spread[key],t))
            counts=row['phase_panels'];row['reported_estimate_recomputed']=max(row['max_gate_deltas'])/(counts[-1]/counts[-2]-1)
            if (d/'confirm_p2.npz').exists():
                b=fields(d/'confirm_p2.npz');row.update(p2_error=error(b,truth),p2_change=error(a,b),p2_seconds=r['confirmation']['seconds'])
                assert np.array_equal(np.load(d/'phase1_panel_endpoints.npy').shape,(counts[-1],2,2))
            if (d/'confirm_p3.npz').exists():
                c=fields(d/'confirm_p3.npz')
                row.update(p3_error=error(c,truth),p2_to_p3=error(b,c),p3_seconds=r['confirmation_p3']['seconds'])
            if (d/'plain.json').exists():row['plain_replay']=json.loads((d/'plain.json').read_text())
        rows.append(row)
    (ROOT/'summary.json').write_text(json.dumps(dict(reference_spread=spread,rows=rows),indent=2)+'\n')
if __name__=='__main__':main()
