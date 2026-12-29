"""A conservative, independent error enclosure. See BOUND.md for proof."""
from metrics import *
def radius(profile_points,chi):
    z,r=profile_points.T
    volume=pi/3*np.sum(np.diff(z)*(r[:-1]**2+r[:-1]*r[1:]+r[1:]**2))
    R=(3*volume/(4*pi))**(1/3)
    C=1+.75*(k*R)**2
    u=C*abs(chi)
    return k*k*volume/(4*pi)*abs(chi)*u/(1-u) if u<1 else np.inf
def center(name,t,chi):
    return b3(name,t)*chi
if __name__=='__main__':
    for name,t,d,tag in [('ogive',60,.001,'ogive_meters'),('flat',9,.001,'false_meters'),
                         ('flat',90,.01,'flat_0.01_0'),('cone',90,.01,'cone_0.01_0')]:
        r=read(tag)['result']
        z=center(name,t,d)
        e=radius(profile(name,12 if name=='ogive' else 1),d)
        peak=max(abs(center(name,a,d)) for a in np.linspace(0,180,181))
        print(name,t,d,'center',z,'absolute radius',e,'relative',e/abs(z),'reference peak at integer angles',peak)
        for p in ['HH','VV']:
            v=next(row for row in r['co_solved_samples'][p] if row['theta_inc_deg']==t)
            got=v['rcs_amp_real']+1j*v['rcs_amp_imag']
            lower=max(0,abs(got-z)-e)
            print(p,got,v['rcs_db'],'vs',10*np.log10(4*pi*abs(z)**2),'error at least local/peak',lower/(abs(z)+e),lower/(peak+e))
