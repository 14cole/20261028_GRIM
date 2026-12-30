"""Evaluate all 18 independent azimuths at the offset found by the fine scan."""
from scan import *
def run(folder):
    p,ix,left,right=field.geo()
    L=p.shape[1]
    z=np.r_[p[0,:,0,2]+.5*(p[0,:,3,2]-p[0,:,0,2]),p[0,1:,0,2]]
    phase=2j*np.pi*abs(z[:,None]-z[None,:])/299.792458
    freq=10000.028
    b,c=field.drive(p,ix,2*np.pi*freq/299.792458,6,np.arange(0,90,5))
    fields={}
    for order in [246,346]:
        def read(x):return np.load(Path(folder)/f'm{order}_{10000+x:g}.npy')
        H=[read(n)*np.exp(phase*n) for n in NODES]
        a=interp(NODES,H,.028)*np.exp(-phase*.028)
        f,d,x=field.solve(a,b,c)
        fields['q'+str(order)]=np.tile(f,(4,1,1))
        fields['d'+str(order)]=d
        print(order,d[0],f[0,-1])
    np.savez_compressed(HERE/'azimuth.npz',MHz=freq,**fields)
if __name__=='__main__':run(sys.argv[1])
