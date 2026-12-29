"""Public plot paths. Analytic expectations are computed before calls."""
import csv
from pathlib import Path
import numpy as np

C = 299792458.
OUT = Path(__file__).parent


def grid(a,f,z):
    from GRIM_Backend.datasets.grid import RcsGrid
    return RcsGrid(a,[0.],f,['HH'],rcs=z[:,None,:,None],
                   units=dict(azimuth='deg',frequency='Hz',elevation='deg'))


def profile(a,f,z):
    from GRIM_Backend.plotting.requests import PlotPlan,PlotRequest
    from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
    d = grid(a,f,z)
    p = PlotPlan('synthetic',d,(np.arange(len(a)),[0],np.arange(len(f)),[0]))
    req = PlotRequest('az_vs_range',d,(p,),options=dict(window='Hanning',unit_scale=1.))
    return prepare_azimuth_range(req).items[0]


def unit(a,f,r):
    return np.tile(np.exp(-4j*np.pi*f*r/C),(len(a),1))


def sparse():
    # Frequencies on a row lie on a 20 MHz lattice. Returns separated
    # by c/(2*20 MHz) are indistinguishable, even with isolated holes.
    f = 9e9+1e7*np.arange(101)
    period = C/(2*20e6)
    for coarse,holes in [(2,False),(3,False),(8,False),(8,True)]:
        a = np.arange(16.)
        z = unit(a,f,2.0)
        z[:coarse,1::2] = np.nan
        if holes:
            z[np.arange(coarse),2*np.arange(coarse)+12] = np.nan
        result = profile(a,f,z)
        y = result['range_axis']
        r = result['display'][0]
        where = abs(y-(2-period))<.08
        alias = np.nanmax(r[where]) if np.isfinite(r[where]).any() else None
        print('sparse',coarse,holes,'expected',period/2,'shown',max(y[np.isfinite(r)]),
              'alias dB',alias,'true peak dB',np.nanmax(r[abs(y-2)<.08]))


def weights():
    # Constant unit field in the first half, zero in the second.
    # Spacing weights for repeated coarse rows should equalize angular votes.
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    f = 9e9+1e7*np.arange(101)
    a = np.arange(16.)-7.5
    for holes in (0,1,2):
        z = np.zeros((len(a),len(f)),complex)
        z[:8] = 1
        z[:8,1::2] = np.nan
        if holes:
            z[np.arange(8),2*np.arange(8)+12] = np.nan
        if holes==2:
            z[8+np.arange(8),np.arange(8)+12] = np.nan
        # Apply full endpoint widths, holes get zero weight.
        w = np.isfinite(z)*np.where(a[:,None]<0,2,1)
        expected = 20*np.log10(np.nansum(z.real*w)/w.sum())
        b = form_isar(grid(a,f,z),window='Rectangular',aperture_mode='coherent')[0][0]
        x,y = b['x_range'],b['y_range']
        got = 20*np.log10(b['magnitude'][np.argmin(abs(x)),np.argmin(abs(y))])
        print('ISAR spacing',holes,'expected',expected,'got',got)


def jitter():
    rows = []
    a = np.arange(4.)
    for n in [17,33,65,129]:
        for seed in range(20):
            freq = 9e9+1e7*(np.arange(n)+np.random.default_rng(seed).uniform(-.27,.27,n))
            ideal = C/(4*1e7)
            for fraction in [.5,.8,.9,.95,.98]:
                R = ideal*fraction
                z = unit(a,freq,R)
                z[3,n//2] = np.nan
                res = profile(a,freq,z)
                y = res['range_axis']
                if R>y[-1]:
                    continue
                for i in (0,3):
                    row = res['display'][i]
                    peak = np.nanargmax(row)
                    closest = np.argmin(abs(y-R))
                    rows.append(dict(n=n,seed=seed,fraction=fraction,hole=int(i==3),true_m=R,
                                     got_m=y[peak],peak_db=row[peak],closest_db=row[closest],
                                     loss_bound=res['range_scalloping_loss_db'],excess=-row[peak]-res['range_scalloping_loss_db']))
    with (OUT/'jitter.csv').open('w',newline='') as fp:
        w = csv.DictWriter(fp,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for h in [0,1]:
        for s in [.5,.8,.9,.95,.98]:
            sub = [r for r in rows if r['hole']==h and r['fraction']==s]
            print(h,s,len(sub),sum(r['excess']>.1 for r in sub),max(sub,key=lambda r:r['excess']))


def area():
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    from GRIM_Backend.isar.support import without_rounding
    for shift in (0,43):
        a = np.r_[np.arange(-20,0,.25),np.arange(0,21.)]+shift
        f = 9e9+20e6*np.arange(81)
        center = a.mean()
        # Continuous projection at each acquired look using adjacent steps.
        da = np.maximum(np.diff(a,prepend=a[0]),np.diff(a,append=a[-1]))
        across,along = C/(4*max(f)*np.radians(da)), C/(4*20e6)
        b = form_isar(grid(a,f,unit(a,f,0)),aperture_mode='coherent',retain_complex=True)[0][0]
        x,y = b['x_range'][:,None], b['y_range'][None,:]
        assert abs(center-b['mask_inverse']['look_center_degrees'])<1e-6
        q = np.zeros_like(b['magnitude'],float)
        for t,m in zip(np.radians(a-center),across):
            q = np.maximum(q,np.maximum(abs(x*np.cos(t)-y*np.sin(t))/m,abs(x*np.sin(t)+y*np.cos(t))/along))
        from GRIM_Backend.isar.geometry import blank_unsupported
        valid = np.isfinite(blank_unsupported(b,b['magnitude'].copy()))
        print('area',shift,'shown',valid.sum(),'excess',np.sum(valid&(q>1.01)),
              'hidden',np.sum((~valid)&(q<.99)),'worst',q[valid].max())
    for step in [.105,.11,.12,.125,.13,.14,.15,.175,.19,.21,.225]:
        a = np.linspace(-50,50,101)*step
        rounded = np.round(a,1)
        fit,u = without_rounding(rounded)
        print('rounded',step,'inferred',u,'max reconstruction error deg',max(abs(fit-a)))


if __name__=='__main__':
    sparse()
    weights()
    area()
    jitter()
