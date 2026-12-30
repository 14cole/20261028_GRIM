"""Apply the R2 screen to the changed radius and irregular blade spacing."""
from pathlib import Path
import sys
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'R2'))
import score as s
import numpy as np
import pandas as pd

def main():
    frames=[]
    stats=[]
    costs=[]
    # draw writes to the evidence directory for this trial.
    import reference
    reference.HERE=base
    for path in sorted(base.glob('*.npz')):
        with np.load(path) as x:
            costs.append(dict(run=path.stem,**{k:x[k].ravel()[-1] for k in x.files if x[k].ndim<=1}))
    pd.DataFrame(costs).to_csv(base/'resources.csv',index=False)
    for f in (3,5):
        full=[np.load(base/f'direct_{n}_{f}{ext}.npz') for n,ext in [(4,''),(4,'_flip'),(3,''),(3,'_flip')]]
        R=np.array([s.db(x['amp']) for x in full])
        x=np.load(base/f'hybrid_4_{f}.npz')
        z=np.load(base/f'check_4_{f}.npz')
        ok=np.ptp(R,axis=0)<=.5
        a=x['amp'][-2]
        y=z['amp'][-1]
        assert x['mode'][-2]==z['mode'][-1]==48
        level=s.rows('three',f,R,a,x['free'][-2],x['bare'][-2],y,x['amp'][-1])
        for name,r in zip(['n4_flip','n3','n3_flip'],R[1:]):
            level[name+'_dBsm']=r.ravel()
            level[name+'_dB']=r.ravel()-R[0].ravel()
        # Additional runs after scoring. Keep the original screen fixed.
        refined=np.load(base/f'hybrid_5_{f}.npz')
        for name,field in [('n5',np.load(base/f'direct_5_{f}.npz')['amp']),
                ('n5_flip',np.load(base/f'direct_5_{f}_flip.npz')['amp']),
                ('coupled5',refined['amp'][-2])]:
            level[name+'_dBsm']=s.db(field).ravel()
            level[name+'_dB']=level[name+'_dBsm']-R[0].ravel()
        level['coupled5_minus_n5_dB']=level.coupled5_dBsm-level.n5_dBsm
        level['coupled5_minus_n5_flip_dB']=level.coupled5_dBsm-level.n5_flip_dBsm
        s.draw('three',f,R[0],{'Whole n=5':level.n5_dBsm.to_numpy().reshape(a.shape),
            'Whole n=5 reversed':level.n5_flip_dBsm.to_numpy().reshape(a.shape),
            'Coupled n=5':s.db(refined['amp'][-2])},'followup',.5,ok)
        frames.append(level)
        s.draw('three',f,R[0],{'Root blocked':s.db(x['free'][-2]),'Coupled':s.db(a)},'cut',3,ok)
        s.draw('three',f,R[0],{'Order 8':s.db(x['amp'][1]),'Order 48':s.db(a),
                'Finer body':s.db(y)},'orders',.5,ok)
        for run in (x,z):
            for j,h in enumerate(run['mode']):
                err=abs(s.db(run['amp'][j])-R[0])
                stats.append(dict(GHz=f,body_elements=int(run['body_elements']),mode=h,
                    rel_root=s.rel(run['root'][j],full[0]['root']),rel_field=s.rel(run['amp'][j],full[0]['amp']),
                    max_abs_dB=err.max(),max_screened_dB=err[ok].max(),over_half=(err>.5).sum(),
                    over_half_screened=(err[ok]>.5).sum(),over3=(err>3).sum(),residual=run['residual'][j],
                    vs_primary_dB=abs(s.db(run['amp'][j])-s.db(a)).max()))
    pd.DataFrame(stats).to_csv(base/'modes.csv',index=False)
    s.summarize(pd.concat(frames,ignore_index=True),base)

if __name__=='__main__':main()
