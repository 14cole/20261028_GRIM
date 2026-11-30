import numpy as np, trefftz
lam=0.0999; rect=np.array([(-.05,-.03),(.05,-.03),(.05,.03),(-.05,.03)])
pr=trefftz.Conductor([rect],3.0,n_pole=60,n_multi=2,offsets=(lam/16,lam/8,lam/4),per_wavelength=50)
inc=np.array([0.0,35.0,90.0]); F,rf,rc=pr.solve("TM",inc); print("res",rf)
obs=np.arange(0,360,0.5); B=trefftz.far(pr.src,pr.k,obs)@pr.coef      # f(obs, inc)
fwd=np.array([(trefftz.far(pr.src,pr.k,np.array([a+180.0]))@pr.coef[:,i])[0] for i,a in enumerate(inc)])
I=np.sum(np.abs(B)**2,axis=0)*np.deg2rad(0.5)
print("int|f|^2",I); print("-2pi Re f_fwd",-2*np.pi*fwd.real, " 2pi Im", 2*np.pi*fwd.imag, "fwd", fwd)
