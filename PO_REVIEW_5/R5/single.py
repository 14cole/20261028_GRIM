"""A single 5 GHz input already places two different heights in the same run."""
from replay import *
az=np.arange(0.,360.,5.)
f=5.
with (OUT/'standalone.csv').open('w') as fp:
    rows=csv.writer(fp,lineterminator='\n')
    rows.writerow('case triangles GHz az_deg el_deg pol submitted_dBsm trial_dBsm delta_dB depth_dB'.split())
    for name,t,_,el in cuts():
        base,e,_=run(t,az,el,[f])
        if name=='pilot':
            assert len(e.low.height)==2 and (e.low.share@e.rungs[:,0]>0).all()
            print('heights and weights',1000*e.low.height,e.low.share@e.rungs[:,0],flush=True)
        with independent():ind,_,_=run(t,az,el,[f])
        a,b=base[:,0],ind[:,0]
        for (i,p),x in np.ndenumerate(a):
            rows.writerow([name,len(t),f,az[i],el,('VV','HH')[p],x,b[i,p],b[i,p]-x,a[:,p].max()-x])
        print(name,np.max(abs(a-b)),np.sum(abs(a-b)>3),flush=True)
        fp.flush()
