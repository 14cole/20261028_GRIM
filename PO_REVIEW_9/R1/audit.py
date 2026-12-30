"""Independent checks of cyclic elimination, phase, normalization and change of grid."""
from whole import *
from scipy.special import spherical_jn,spherical_yn
import pandas as pd

def exact(k,r,N):
    # Backscatter of PEC sphere, Hankel of second kind for exp(+i wt).
    x=k*r
    n=np.arange(1,N+1)
    j,y=spherical_jn(n,x),spherical_yn(n,x)
    a=x*spherical_jn(n,x,derivative=True)+j
    b=x*spherical_yn(n,x,derivative=True)+y
    return 1j*np.dot((-1.)**n*(2*n+1),a/(a-1j*b)-j/(j-1j*y))/(2*k)

def audit(tag='audit'):
    az=np.arange(0.,90.,5.)
    el=np.array([-60.,0.,60.])
    d,e=looks(az,el)
    rows=[];stats=[]
    db=lambda a:10*np.log10(4*np.pi*abs(a)**2)
    def save(kind,n,M,f,x,y,z,cost,shape):
        delta=db(x)-db(y)
        for i,(u,v) in enumerate(zip(x,y)):
            h,j=divmod(i,6)
            rows.append([kind,n,M,f,az[h],el[j//2],['VV','HH'][j%2],db(v),db(u),db(u)-db(v),
               np.max(db(y[j::6]))-db(v),abs(u-v),float(np.degrees(np.angle(u/v))),abs(db(v)-db(z[i]))])
        stats.append([kind,n,M,f,shape,len(x),cost['cpu_s'],cost['wall_s'],cost['peak_MiB'],
                  cost['diag'][:,1].max(),cost['diag'][:,0].max(),abs(delta).max(),relative(x,y)])
    for f in (3,5):
        k=2*np.pi*f/.299792458
        p,i,q,j,E,meta=make(2,96,f==5,compact=True)
        rule=(3,4,6)
        b=run(p,i,k,rule,d,e,(q,j,E))
        t=time.process_time();w=time.perf_counter()
        a=full(p,i,q,j,E,k,rule,d,e)
        b.update(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,peak_MiB=rss())
        save('dense',2,96,f,b['amp'],a,a,b,meta['panels'])
        assert relative(b['amp'],a)<1e-9
        # A translated sphere tests the two-way phase as well as magnitude.
        r=.046
        center=.083
        for n in (12,24,48):
            theta=np.linspace(-np.pi/2,np.pi/2,n+1)
            line=np.stack([r*np.cos(theta),center+r*np.sin(theta)],1)
            line[[0,-1],0]=0
            M=2*n
            p,i=strip(line,M,0)
            b=run(p,i,k,(3,5,7),d,e)
            phase=np.repeat(np.exp(2j*k*center*d[:,2]),2)
            a=exact(k,r,46)*phase
            other=exact(k,r,26)*phase
            save('sphere',n,M,f,b['amp'],a,other,b,M*n)
            np.testing.assert_allclose(a,other,rtol=1e-12)
    pd.DataFrame(rows,columns='control n M GHz az_deg el_deg pol ref_dBsm whole_dBsm delta_dB depth_dB diff_m phase_deg trunc_dB'.split()).to_csv(HERE/(tag+'_levels.csv'),index=False)
    table=pd.DataFrame(stats,columns='control n M GHz panels samples cpu_s wall_s peak_MiB residual condition max_dB relative'.split())
    print(table.to_string(index=False))
    table.to_csv(HERE/(tag+'_summary.csv'),index=False)
if __name__=='__main__':
    library(sys.argv[1])
    audit(*sys.argv[2:])
