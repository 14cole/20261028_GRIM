"""Supplemental off-grid amplitude tests around the exact tilted-line cross null."""
import exact
from exact import *
from ghost_backend.assembly.fields import sum_features

def run():
    t=30.
    offsets=np.array([-1.5,-.15,-.015,0.,.015,.15,1.5])
    peak=np.max(abs(line(t)),axis=(0,1))
    exact.CUT=90.+offsets
    tangent,n,d=frame(t)
    z=line(t)
    s=np.stack((MID-L*tangent/2,MID+L*tangent/2))[None,:,:]
    placement=dict(delta='change.grim',perimeter=s,normal=n)
    spectra=[sum_features(None,[placement],d,f) for f in F]
    for j,pol in enumerate(['vv','hh','vh']):
        a=np.stack([sample['amp_'+pol] for sample in spectra],axis=1)
        for i,off in enumerate(offsets):
            u=z[i,:,j]
            pct=100*np.max(abs(a[i]-u))/peak[j]
            if j==2 and off==0.:
                print(pol,'central null % of VH peak',pct)
                assert pct<1.e-8
                continue
            ratio=a[i]/u
            db=max(abs(20*np.log10(abs(ratio))))
            deg=max(abs(np.angle(ratio,deg=True)))
            below=20*np.log10(min(abs(u))/peak[j])
            print(pol,off,'min dB, max absolute dB/deg/peak %',below,db,deg,pct)
            assert db<.2 and deg<2. and pct<2.

if __name__=='__main__':
    run()
