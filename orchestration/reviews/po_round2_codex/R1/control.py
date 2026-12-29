"""Angular symmetry control for one fixed, centered, perfectly conducting sphere."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import csv

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from spheres import sphere,write_stl,estimate_body_from_mesh
import numpy as np
from score import standard,check,C
from scipy.special import spherical_jn as j, spherical_yn as y
import mpmath as mp

F = np.arange(1,10.01,.5)
AZ = np.arange(0.,360.,5.)


def measure(folder):
    mesh = folder/'sphere.stl'
    write_stl(mesh,sphere(32,25))
    out=[]
    for option in (False,True):
        ret=estimate_body_from_mesh(mesh,units='meters',output_grim=mesh.with_suffix('.grim'),
                                  azimuths_deg=AZ,elevations_deg=[0],frequencies_ghz=F,round_body=option)
        with np.load(ret['output'],allow_pickle=False) as a:
            np.testing.assert_array_equal(a['frequencies'],F)
            np.testing.assert_array_equal(a['azimuths'],AZ)
            np.testing.assert_array_equal(a['polarizations'][:2],['VV','HH'])
            assert 'exp(+jwt)' in str(a['phase_reference'])
            out.append(a['rcs_complex'][:,0,:,:2])
    return np.stack(out)


def exact(f):
    # Outgoing Hankel of the second kind for exp(+jwt).
    k = 2*np.pi*f*1e9/C
    x = k*.025
    n = np.arange(1,61)
    u,v = j(n,x),y(n,x)
    p,q = u+x*j(n,x,True),v+x*y(n,x,True)
    s = ((-1.)**n*(2*n+1)*(p/(p-1j*q)-u/(u-1j*v))).sum()
    z = 1j*s/(2*k)
    with mp.workdps(60):
        w = 2*mp.pi*float(f)*10**9/C
        t = w/40
        a = -1j*mp.exp(1j*t)
        b = -(1+1j/t)*mp.exp(1j*t)
        total=0
        for m in range(1,101):
            total+=(-1)**m*(2*m+1)*(-1j)/(b*(a-m*b/t))
            a,b=b,(2*m+1)*b/t-a
        other = complex(1j*mp.conj(total)/(2*w))
    assert abs(other-z)<1e-13 and abs(standard(25,f)-check(25,float(f)))<1e-9
    return z,abs(z-other)


def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)


def evaluate(fields):
    truth,verification=map(np.array,zip(*(exact(f) for f in F)))
    np.testing.assert_allclose(db(truth),[standard(25,f) for f in F],rtol=0,atol=1e-9)
    diff=fields-truth[None,None,:,None]
    mean=fields.mean(axis=1,keepdims=True)
    residual=fields-mean
    actual=db(fields)-db(truth)[None,None,:,None]
    avg_err=db(mean)-db(truth)[None,None,:,None]
    miss=abs(actual)>3
    depth=db(truth).max()-db(truth)
    if not np.isfinite(actual).all():
        raise ArithmeticError('nonfinite')
    print('Max reference deviation',max(verification))
    with (HERE/'looks.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['setting','pol','az_deg','el_deg','GHz','reference_dBsm','test_dBsm','delta_dB','depth_dB',
                    'ref_real_m','ref_imag_m','difference_real_m','difference_imag_m','reference_check_m'])
        for s,i,k,h in np.ndindex(fields.shape):
            d=diff[s,i,k,h]
            w.writerow([['PO','GHOST_option'][s],['VV','HH'][h],AZ[i],0,F[k],db(truth[k]),
                        db(fields[s,i,k,h]),actual[s,i,k,h],depth[k],truth[k].real,truth[k].imag,
                        d.real,d.imag,verification[k]])
    with (HERE/'summary.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['setting','pol','total','over3','over3_mean_only','changed_status',
                    'angular_fraction_squared_error','max_signed_dB','miss_under_10','total_under_10','miss_10plus','total_10plus'])
        for s,name in enumerate(['PO','GHOST_option']):
            for h,p in enumerate(['VV','HH']):
                err=actual[s,:,:,h]
                bad=miss[s,:,:,h]
                flat=np.broadcast_to(abs(avg_err[s,0,:,h])>3,bad.shape)
                ratio=np.sum(abs(residual[s,:,:,h])**2)/np.sum(abs(diff[s,:,:,h])**2)
                w.writerow([name,p,err.size,bad.sum(),flat.sum(),(flat!=bad).sum(),ratio,
                            err.flat[abs(err).argmax()],bad[:,depth<10].sum(),bad[:,depth<10].size,
                            bad[:,depth>=10].sum(),bad[:,depth>=10].size])
    from figures import render
    render(AZ,F,fields,truth,diff,actual,db)


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        observed=measure(Path(tmp))
    evaluate(observed)
