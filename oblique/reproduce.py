"""Recompute the main extrema directly at doubled groove order. No CSV needed."""
from measure import *

def replay(kind,size,material,t,phi,pol):
    n=320 if kind=='groove' else 40
    f=10.*np.cos(np.deg2rad(t))
    s=np.array([evaluate(kind,size,material,n,False,angle) for angle in [t,0.]])
    table=2j*np.conj(s.diagonal(axis1=-2,axis2=-1))
    sampler=SeamCoefficients(10.,PHI,table[1,:,0],table[1,:,1],convention=ELECTRIC_LINE,
          slant_frequencies_ghz=[f,10.],slant_tm=table[:,:,0],slant_te=table[:,:,1])
    p=0 if pol=='TM' else 1
    j=np.flatnonzero(PHI==phi)[0]
    est=np.conj(sampler.sample(np.array([phi]),np.array([f/10.]))[p][0]/2j)
    ref=evaluate(kind,size,material,n,True,t)[j,p,p]
    old=evaluate(kind,size,material,n//2,True,t)[j,p,p]
    print(kind,size,material,t,phi,pol,'estimated, reference, signed error, ref refinement dB',
          *(round(float(z),6) for z in [db(est),db(ref),db(est/ref),db(old/ref)]))
    assert abs(db(est/ref))>3. and abs(db(old/ref))<.1

if __name__=='__main__':
    replay('groove',6.,'absorber',75.,30.,'TM')
    replay('groove',12.,'resin',75.,30.,'TM')
    replay('groove',12.,'absorber',60.,30.,'TE')
    replay('cylinder',2.,'resin',75.,90.,'TE')
    replay('difference',1.,'absorber',75.,90.,'TE')
