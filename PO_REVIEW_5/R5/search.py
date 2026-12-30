"""Exploratory frequency sweep near the pilot change, prior to a separate fixed-input replay."""
from slot import *
az=np.array([15.])
el=9.
f=np.arange(3350,3451)*.001
a,_,_=run(slot(),az,el,f)
b,_,_=run(slot(),az,el,np.r_[f,7.])
delta=b[0,:len(f)]-a[0]
with (OUT/'search.csv').open('w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow('GHz pol base_dBsm with7_dBsm delta_dB'.split())
    for (i,p),x in np.ndenumerate(delta):
        w.writerow([f[i],('VV','HH')[p],a[0,i,p],b[0,i,p],x])
ij=np.unravel_index(abs(delta).argmax(),delta.shape)
print('largest',f[ij[0]],ij[1],a[0][ij],b[0][ij],delta[ij],np.sum(abs(delta)>3))
