"""Add literals and reference arrays from the f46096f interface investigation."""
import json,shutil,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent; src=Path(sys.argv[1]);rows=[r for r in json.loads((root/'cases.json').read_text()) if r['fixture']!='facing'];refs=[]
for key in ['gap-n80-r1.00-p3-dense-0','gap-n80-r1.00-p2-dense-0','gap-n48-r1.00-p3-dense-0']:
    with np.load(src/'results'/(key+'.npz')) as z:refs.append({k:np.array(z[k]) for k in ('TE','TM','angles')})
z=refs[0];unc={k:float(max(np.max(abs(q[k]-z[k]))/np.max(abs(z[k])) for q in refs)) for k in ['TE','TM']};np.savez_compressed(root/'refs/facing.npz',angles_deg=z['angles'],ref_TE=z['TE'],ref_TM=z['TM'],**{f'check{j}_{k}':q[k] for j,q in enumerate(refs[1:]) for k in ['TE','TM']})
for tgt in [.001,.0001]:
 for n,q,alignment in [(0,1,False),(2,.5,False),(2,.22,False),(3,.22,True)]:
    stem='gap_aligned' if alignment else 'gap';geo=f'facing_L{n}_q{q:g}.geo';shutil.copyfile(src/'geometries'/f'{stem}-n6-r{q:.2f}.geo',root/'fixtures'/geo);rows.append(dict(key=geo[:-4]+f'_t{tgt:g}',geo=geo,fixture='facing',frequency=3.,layers=n,ratio=q,target=tgt,reference_uncertainty=unc))
(root/'cases.json').write_text(json.dumps(rows,indent=1)+'\n');print(len(rows))
