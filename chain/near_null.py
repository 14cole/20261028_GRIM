"""Supplemental off-grid amplitude tests around the exact tilted-line cross null."""
import exact
from exact import *
from ghost_backend.assembly.fields import sum_features

def run(spacing=3.):
    failures=[]
    t=30.
    offsets=np.array([-1.5,-.15,-.015,0.,.015,.15,1.5])
    peak=np.max(abs(line(t)),axis=(0,1))
    exact.CUT=90.+offsets
    tangent,n,d=frame(t)
    z=line(t)
    s=np.stack((MID-L*tangent/2,MID+L*tangent/2))[None,:,:]
    placement=dict(delta='change.grim',perimeter=s,normal=n)
    spectra=[sum_features(None,[placement],d,f) for f in F]
    # For this cylinder the entire cut dependence of the local coefficients
    # is the common translation phasor. Predict the complex chord analytically.
    def phase(theta):
        u=np.deg2rad(theta)
        return np.exp(2j*np.outer(CENTER[0]*np.cos(u)+CENTER[1]*np.sin(u),K))
    low=np.floor(exact.CUT/spacing)*spacing
    fraction=(exact.CUT-low)[:,None]/spacing
    q=((1-fraction)*phase(low)+fraction*phase(low+spacing))/phase(exact.CUT)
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
            # Apply the original complex/dB/phase gates to deviation from the
            # analytic interpolation chord, separately from the physical field.
            assert max(abs(20*np.log10(abs(ratio/q[i]))))<.2
            assert max(abs(np.angle(ratio/q[i],deg=True)))<2.
            assert 100*np.max(abs(a[i]-u*q[i]))/peak[j]<2.
            if db>.2 or deg>2. or pct>2.:
                jmax=abs(20*np.log10(abs(ratio))).argmax()
                print('FLAG at largest dB deviation',pol,off,F[jmax],a[i,jmax],u[jmax],
                      'dB rel peak',20*np.log10(abs(u[jmax])/peak[j]),
                      'error dB',20*np.log10(abs(ratio[jmax])),
                      'err pct',100*abs(a[i,jmax]-u[jmax])/peak[j],
                      'chord dB',20*np.log10(abs(q[i,jmax])))
                failures.append((pol,off))
    print('Flagged angle/channel pairs',failures)
    if spacing==1.5:
        assert not failures

if __name__=='__main__':
    run()
