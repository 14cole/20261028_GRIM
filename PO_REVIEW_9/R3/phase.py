"""Negative controls for phase, direction and polarization at constant reference origin."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
def results():
    rows=[]
    for j,f in enumerate((3,5)):
        with np.load(HERE/f'ghost_{f}.npz') as z,np.load(HERE.parents[1]/'PO_REVIEW_8/R2/parts.npz') as tab:
            a=z['amp'][-1,0]
            b=tab['ghost'][0,:,j]
            el=z['el']
        phase=np.exp(4j*np.pi*f/.299792458*1.2192*np.sin(np.radians(el)))[:,None]
        trials={'aligned':a,'untranslated':a/phase,'opposite_phase':a/phase**2,
                'conjugate':a.conj(),'swap_VV_HH':a[:,::-1],'reverse_elevation':a[::-1]}
        for name,x in trials.items():
            for k,p in np.ndindex(3,2):
                rows.append(dict(GHz=f,az_deg=0.,el_deg=el[k],pol=['VV','HH'][p],trial=name,
                    tab_dBsm=10*np.log10(4*np.pi*abs(b[k,p])**2),trial_dBsm=10*np.log10(4*np.pi*abs(x[k,p])**2),
                    delta_dB=20*np.log10(abs(x[k,p]/b[k,p])),delta_deg=np.angle(x[k,p]/b[k,p],deg=True),
                    rel_pct=100*abs(x[k,p]/b[k,p]-1),delta_m=abs(x[k,p]-b[k,p])))
    return pd.DataFrame(rows)
if __name__=='__main__':results().to_csv(HERE/'phase.csv',index=False)
