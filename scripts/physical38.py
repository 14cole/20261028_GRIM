"""Independent reference self-checks using radiation balance, receiver exchange and rigid motions."""
import smooth38
from runner38 import *
from unittest.mock import patch
def all_checks():
    for family,c,f in [('skew',400,1.48),('skew',800,1.48),('lobes',9,.72),('ring',400,1.48)]:
        n=384 if c==800 else 256
        x,e=smooth38.evaluate(family,n,f,c,check='physics')
        delta=np.array([.041,-.033])
        a=np.deg2rad(37)
        rot=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
        points=[t@rot+delta for t in smooth38.xy(family,n)]
        with patch.object(smooth38,'xy',return_value=points):
            y,_=smooth38.evaluate(family,n,f,c)
        phi=np.deg2rad(np.arange(361))
        phase=np.exp(2j*2*np.pi*f*1.e9/299792458*(delta@np.stack((np.cos(phi),np.sin(phi)))))
        expected=x[(np.arange(361)-37)%360]*phase[:,None]
        print(family,c,max(q['reciprocity'] for q in e),max(q['net_flux'] for q in e),metric(y,expected)['rel'],flush=True)
        yield dict(family=family,core=c,f=f,n=n,checks=e,rigid=metric(y,expected))
if __name__=='__main__':stream(sys.argv[1],all_checks())
