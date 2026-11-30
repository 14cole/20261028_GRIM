import json
from pathlib import Path
from collections import defaultdict
import numpy as np
from mfs import ANGLES,geometry
from refs.coated_reference import bare_fields
store=Path(__file__).resolve().parent
def load(f):
    with np.load(f) as z: return {p: z[p] for p in ('TE','TM')}
def compare(a,b): return {p:float(np.max(np.abs(a[p]-b[p]))/np.max(np.abs(b[p]))) for p in ('TE','TM')}
def report():
    ref={'polygon':load(store/'refs/asymmetric_s128.npz'),'pair':load(store/'refs/pair-tmatrix-L48.npz'),
         'close':load(store/'refs/close-tmatrix-L64.npz')}
    for g in ('coated','thin'):
        f,media,edges=geometry(g)
        ref[g]=bare_fields(f*1e9,edges[1].radius,edges[0].radius,*media[1],ANGLES,edges[0].center)
    for n in (64,128):
        f=store/'shipping'/f'ellipse-{n}-p2.npz'
        if f.exists(): ref[f'ellipse-{n}']=load(f)
    f512=store/'shipping/ellipse-512-p2.npz'
    if f512.exists():
        f256=load(store/'shipping/ellipse-256-p2.npz');f512=load(f512)
        ref['ellipse']={p:f512[p]+(f512[p]-f256[p])/3 for p in f512}
    full={}
    for shape in ('ellipse','ellipse15','slender15'):
        f=store/'shipping'/f'{shape}-512-p2.npz'
        if f.exists():
            def ext(count):
                a=load(store/'shipping'/f'{shape}-{count//2}-p2.npz')
                b=load(store/'shipping'/f'{shape}-{count}-p2.npz')
                return {p:b[p]+(b[p]-a[p])/3 for p in b}
            ref[shape]=ext(512)
            full[shape+'_extrapolated_256_vs_512']=compare(ext(256),ref[shape])
            full[shape+'_P2_256_vs_512']=compare(load(store/'shipping'/f'{shape}-256-p2.npz'),load(f))
    rows=[]
    for path in sorted((store/'results').glob('*.json')):
        a=json.loads(path.read_text()); name=a['geometry']
        if name not in ref: continue
        with np.load(path.with_suffix('.npz')) as z: np.testing.assert_array_equal(z['angles'],ANGLES)
        err=compare(load(path.with_suffix('.npz')),ref[name]); check=max(v['heldout_max'] for v in a['quality'].values()); worst=max(err.values());n=a['sources_per_contour_requested']
        rows.append(dict(case=name,N=n,placement=a.get('placement','radial'),offset=a['offset'],TE=err['TE'],TM=err['TM'],heldout=check,field_pass=worst<=1e-3,pass_both=worst<=1e-3 and check<=1e-3,condition=max(v['condition'] for v in a['quality'].values()),unknowns=a['quality']['TE']['unknowns'],run_s=a['wall_s'],process_s=a.get('process_wall_s'),MiB=a['peak_MiB']))
    for t in sorted(ref):
        r=[d for d in rows if d['case']==t]
        if r:
            best=min(r,key=lambda x:max(x['TE'],x['TM']))
            qualified=[d for d in r if d['pass_both']]
            print(t,len(r),'best',best['N'],best['offset'],format(best['TE'],'.3g'),format(best['TM'],'.3g'),format(best['heldout'],'.3g'),'pass',len(qualified),'first', ([ (x['N'], x['offset'],round(x['run_s'],3),round(x['MiB'],1)) for x in sorted(qualified,key=lambda x:x['run_s'])[:1]]))
    for n in (64,128,256,512):
        f=store/'shipping'/f'ellipse-{n}-p2.npz'
        if f.exists() and 'ellipse' in ref: full[f'P2_inscribed_{n}_vs_extrapolated_smooth']=compare(load(f),ref['ellipse'])
    for n in ('polygon-auto','ellipse-128-auto','ellipse-128-p3'):
        f=store/'shipping'/f'{n}.npz'
        if f.exists(): full[n]=compare(load(f),ref['polygon' if n.startswith('polygon') else 'ellipse-128'])
    full['polygon_two_reference_spread']=compare(load(store/'refs/asymmetric_s64.npz'),ref['polygon'])
    both={p+'_'+pol:y for p,f in ref.items() for pol,y in f.items()}; np.savez_compressed(store/'refs/combined.npz',angles=ANGLES,**both)
    (store/'summary.json').write_text(json.dumps(dict(rows=rows,controls=full),indent=2)+'\n')
    return rows,full
if __name__=='__main__': report()
