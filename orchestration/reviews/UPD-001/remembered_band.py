"""Remembered azimuth band moved to another axis: directions used must be a subset of the requested ones; what is lost must be announced."""
import numpy as np
from GRIM_Backend.reports.workspace import _fit_azimuth_band as fit
from GRIM_Backend.reports.plot_data import _common_azimuths_in_band as band
rng=np.random.default_rng(2); bad={}; n=0
def dirs(lo,hi): # integer directions in a possibly wrapped band
    s=lo; e=hi if hi>=lo else hi+360
    return {int(x)%360 for x in np.arange(s,e+.5)}
srcaxes=[(-180,180),(0,360),(0,359),(-180,179),(-90,90),(0,180),(-30,30),(90,270)]
for _ in range(20000):
    A=srcaxes[rng.integers(len(srcaxes))]; X=srcaxes[rng.integers(len(srcaxes))]
    lo,hi=rng.integers(A[0],A[1]+1,2)
    if lo==hi: continue
    want=dirs(lo,hi); axis=np.arange(X[0],X[1]+1.); have={int(a)%360 for a in axis}
    (l,h),note=fit((float(lo),float(hi)),(float(X[0]),float(X[1])))
    n+=1
    try: got={int(round(v))%360 for v in band(axis,(l,h),angle_unit='deg',tol=1e-6)}
    except Exception as e: bad.setdefault('raises',[]).append((A,(lo,hi),X,(l,h),note,str(e)[:80])); continue
    inter=want&have
    full=(l,h)==(X[0],X[1])
    if got==inter and (inter==want or note): continue
    if not inter and full and note: continue
    k=('extra dirs' if got-inter else 'missing dirs')+(' SILENT' if not note else ' noted')
    bad.setdefault(k,[]).append((A,(int(lo),int(hi)),X,(l,h),note,len(want),len(inter),len(got)))
print('cases',n)
for k,v in bad.items():
    print(k,len(v)); [print('   ',x) for x in v[:5]]
