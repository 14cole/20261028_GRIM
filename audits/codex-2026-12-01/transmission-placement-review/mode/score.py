"""Independently score stored complex fields against untouched high-resolution GHOST fields."""
from pathlib import Path
import argparse,json
import numpy as np
def fields(f):
    with np.load(f) as z:
        if 'angles' in z: np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
        return {p:z[p] for p in ('TE','TM')}
def compare(x,ref):
    for f in (x,ref):assert all(np.isfinite(a).all() and a.size==180 and np.iscomplexobj(a) for a in f.values())
    return {p:float(np.max(abs(x[p]-ref[p]))/np.max(abs(ref[p]))) for p in ref}
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    ap=argparse.ArgumentParser();ap.add_argument('claude',type=Path);args=ap.parse_args()
    base=args.claude/'results/b'
    out={};comparison={}
    for p in sorted((root/'results').glob('*.npz')):
        tag=p.stem.split('-')[0]
        ref=fields(base/f'ref_oblique_{tag}_g8.npz')
        raw=fields(p)
        delta=compare(raw,ref)
        info=json.loads(p.with_suffix('.json').read_text())
        host=json.loads((p.parent/(p.stem+'.host.json')).read_text())
        out[p.stem]={'error_vs_native_ref':delta,'autofield_vs_this':compare(fields(base/f'auto_oblique_{tag}_1e-3.npz'),raw),'unknowns':info['checks']['TE']['unknowns'],
                    'cond1':{k:info['checks'][k]['cond1'] for k in raw},'wall_s':host['wall'],'MiB':host['peak_MiB']}
        print(p.stem,*[f'{delta[k]:.5g}' for k in raw],round(host['wall'],1),round(host['peak_MiB'],1),flush=True)
    for tag in ('star','near'):
        for a,b in [('flux-q6d6','flux-q8d8'),('direct-q6d6','flux-q6d6')]:
            x,y=[root/'results'/f'{tag}-{v}.npz' for v in (a,b)]
            if x.is_file() and y.is_file():comparison[f'{tag} {a} vs {b}']=compare(fields(x),fields(y))
    for tag in ('star','near'):
        top=root/'results'/f'{tag}-flux-q8d8.npz'
        if not top.exists():continue
        arch=base/f'ladder_oblique_{tag}_unguarded.npz'
        with np.load(arch) as z:
            for i in range(3):
                if f'L{i}_TE' in z:
                    comparison[f'{tag} Claude unguarded L{i} vs flux q8d8']=compare({p:z[f'L{i}_{p}'] for p in ('TE','TM')},fields(top))
    (root/'summary.json').write_text(json.dumps(dict(cases=out,comparisons=comparison),indent=2)+'\n')
