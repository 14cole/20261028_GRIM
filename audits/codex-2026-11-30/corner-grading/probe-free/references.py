"""Extract independent comparison fields from the preceding research archive."""
import argparse, json
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('archive',type=Path,help='unpacked prior coated-nystrom experiment directory')
p.add_argument('--out',type=Path,default=here/'reference')
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
rows={}
for shape,material,mode in [('square','vacuum','core'),('circle','vacuum','outer'),
                            ('square','lossless','core'),('square','lossy','outer')]:
    for ratio in [.98,1.,1.02]:
        key=f'{shape}_{material}_{mode}_{ratio:g}'
        if material=='vacuum' and shape=='square':
            sub=96 if ratio==1 else 64
            src=a.archive/'resonance/results'/f'ghost_core_evacuum_r{ratio:g}_s{sub}_p2.npz'
            keys=['TE','TM'];kind='independent solid PEC mesh without outer interface'
        elif shape=='circle':
            src=a.archive/'resonance/results'/f'circle_n96_outer_r{ratio:g}_d4.npz'
            keys=['exact_TE','exact_TM'];kind='exact translated circular PEC partial-wave expansion'
        elif material=='lossless':
            src=a.archive/'guard/results/fields.npz'; keys=[f'lossless_core_{ratio:g}_d4_{pol}_all_1' for pol in ['TE','TM']]
            kind='independent augmented direct-trace Nyström at depth four'
        else:
            src=a.archive/'resonance/results'/f'ghost_outer_elossy_r{ratio:g}_s24_p2.npz'
            keys=['TE','TM'];kind='independent shipping combined Galerkin reference'
        with np.load(src) as z:
            order=z['angles_deg' if 'angles_deg' in z.files else 'angle']
            assert np.array_equal(order,np.arange(0,360,2))
            fields={pol:z[k] for pol,k in zip(['TE','TM'],keys)}
        np.savez_compressed(a.out/(key+'.npz'),angles_deg=order,**fields)
        rows[key]=dict(reference=str(src.relative_to(a.archive)),arrays=keys,comparison=kind)
(a.out/'index.json').write_text(json.dumps(rows,indent=2)+'\n')
