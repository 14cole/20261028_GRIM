"""Independent smooth reference, small frequency band and split-sample line shape fit."""
from runner38 import *
from smooth38 import evaluate

def shape(n):
    freq=np.arange(-20,21)/40
    response=np.stack([evaluate('skew',n,1.48+f*1.e-3,400)[0] for f in freq])
    values=response[:,:,0]
    keep=np.arange(len(freq))%2==0
    # Fit F(x)*(x-p) = a + b*x + c*x**2, eliminating the polynomial by projection.
    # All VV azimuths share p. No compressed or dense GHOST fields used in fitting.
    x=freq[keep,None]
    t=values[keep]
    def fit(width):
        q=np.linalg.qr(x**np.arange(width))[0]
        r=t-q@(q.T@t)
        b=x*t-q@(q.T@(x*t))
        pole=np.vdot(r,b)/np.vdot(r,r)
        z=lambda w:np.column_stack([w**k for k in range(width-1)]+[1/(w-pole)])
        coef=np.linalg.lstsq(z(x[:,0]),t,rcond=None)[0]
        pred=z(freq)@coef
        background=np.linalg.lstsq(x**np.arange(width),t,rcond=None)[0]
        poly=(freq[:,None]**np.arange(width))@background
        def error(a):return float(abs(a[~keep]-values[~keep]).max()/abs(values[~keep]).max())
        return dict(center=1480+pole.real,imag=pole.imag,Q=(1480+pole.real)/(2*abs(pole.imag)),
                    withheld=error(pred),polynomial=error(poly))
    # Compare a fixed polygon at the original frequency to each nearby smooth prediction.
    selects=('skewp1','skewfixed','skewdouble','skewp2','skewmean','skewmean2')
    matches={}
    for r in load('raw/primary.gz'):
        if r['name'] not in selects:continue
        error=abs(values-decode(r)[:,0]).max(axis=1)/abs(values).max(axis=1)
        best=error.argmin()
        matches[r['name']]=dict(kHz=1000*freq[best],min=float(error[best]),nominal=float(error[20]))
    return dict(n=n,linear=fit(3),quadratic=fit(4),matches=matches,
                response=[[f, *abs(a).max(axis=0).tolist(),*metric(a,response[20])['rel']] for f,a in zip(freq,response)])

if __name__=='__main__':stream(sys.argv[1],map(shape,[160,240]))
