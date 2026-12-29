"""Measurement stress test. All lengths in meters internally."""
from pathlib import Path
import csv
import numpy as np

OUT = Path(__file__).parent
C = 299792458.
A = np.linspace(-10,10,41)
F = np.linspace(8e9,12e9,81)
K = 4*np.pi*F/C
X,Y = .20,.02


def ph(x,y,angle=A,dist=np.inf):
    t = np.radians(angle)[:,None]
    r = x*np.sin(t)+y*np.cos(t)
    if np.isfinite(dist):
        r = np.sqrt(dist**2+2*dist*r+x*x+y*y)-dist
    return np.exp(-1j*K*r)


def pair(angle=A,dist=np.inf):
    return ph(X,Y,angle,dist)+.65j*ph(-.15,0,angle,dist)


T = pair()
P = ph(X,Y)
B = 10*P  # unresolved support 20 dB above primary
GAIN = (.75+.17j)*np.exp(1j*np.linspace(0,2,len(F)))
STANDARD = 1.4+0*T
BOX = np.array([[-.27,-.13],[.32,-.13],[.32,.15],[-.27,.15]])


def grid(x):
    from GRIM_Backend.datasets.grid import RcsGrid
    return RcsGrid(A,[0.],F,['VV'],rcs=x[:,None,:,None],
                   units=dict(azimuth='deg',elevation='deg',frequency='Hz'))


def field(d):
    return d.rcs[:,0,:,0]


def cal(bias):
    measured = GAIN*STANDARD*np.exp(-1j*K*.083)*10**(-bias/20)
    x = grid(T*GAIN).range_calibrate(grid(measured),grid(STANDARD),.083,convention_attested=True)
    assert np.allclose(field(x),T*10**(bias/20),atol=1e-10)
    return field(x)


def diff(deg):
    ref = B*np.exp(1j*np.deg2rad(deg))
    x = grid(T+B).support_referenced_difference(grid(ref),metadata_attested=True,assumptions_attested=True)
    assert np.allclose(field(x),T+B-ref,atol=1e-10)
    return field(x)


def gate(level):
    from GRIM_Backend.datasets.transforms import time_gate
    opts = dict(start_m=-.11, stop_m=.11, taper=.2, compensate=True)
    control = time_gate(grid(np.ones_like(T)),**opts)
    assert np.allclose(field(control),1)
    x = T+10**(level/20)*ph(0,.31)
    return field(time_gate(grid(x), **opts))


def db(x):
    return 20*np.log10(np.maximum(abs(x),1e-14))


def metrics(x):
    from GRIM_Backend.isar.masking import comparison_cuts, image_from_band
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    g = grid(x)
    band = form_isar(g, reconstruction='backprojection',aperture_mode='coherent',retain_complex=True)[0][0]
    img = image_from_band(band,dict(dataset=g,pol_idx=0))
    i,j = np.argmin(abs(img.x-X)),np.argmin(abs(img.y-Y))
    peak = np.unravel_index(np.nanargmax(img.magnitude),img.magnitude.shape)
    inc = field(comparison_cuts(img,BOX,name='pair')[0][1])
    return dict(pixel=db(img.magnitude[i,j]),peak=db(img.magnitude[peak]),
                peak_x=img.x[peak[0]],peak_y=img.y[peak[1]],
                mean=db(np.sqrt(np.nanmean(abs(x)**2))),
                median=db(np.sqrt(np.nanmedian(abs(x)**2))),
                p90=db(np.sqrt(np.nanpercentile(abs(x)**2,90,method='inverted_cdf'))),
                maximum=db(np.nanmax(abs(x)))),inc


def experiments():
    yield 'clean','none',0,T
    for v in [0,.1,.3,.5,1,1.5,2,2.5,3,4,5]:
        yield 'calibration','dB',v,cal(v)
    for v in [0,.1,.25,.5,.75,1,1.5,2,3,4,6,10,15]:
        yield 'support_drift','deg',v,diff(v)
    for v in [-np.inf,-10,0,5,10,15,20,25,30,35,40,45,50]:
        yield 'gate_outside','dB',v,gate(v)
    for seed in range(5):
        rng = np.random.default_rng(seed)
        noise = (rng.normal(size=T.shape)+1j*rng.normal(size=T.shape))/np.sqrt(2)
        for v in [-40,-30,-25,-20,-15,-10,-5,0,5,10,15,20,25,30,35,40]:
            yield f'noise{seed}','dB',v,T+10**(v/20)*noise
    for v in [-40,-30,-25,-20,-18,-16,-14,-12,-10,-8,-6,-4,-2,0,2,4,6,8,10]:
        yield 'background','dB',v,T+10**(v/20)*P
        yield 'cross_leak','dB',v-30,T+10**(v/20)*1j*P
    for v in [.01,.02,.04,.06,.08,.1,.15,.2,.3,.5,.75,1,1.5,2,3,5,8,12,20,30,50]:
        yield 'angle','deg',v,pair(A+v)
    for v in [1,2,4,6,8,10,12,15,18,20,25,30,40,60,80,100,120,150,200]:
        yield 'axis','mm',v,T*ph(v/1000,0)
    for v in [100,50,30,20,15,10,8,6,5,4,3,2,1.5,1,.75,.5]:
        yield 'distance','m',v,pair(dist=v)
    for n in [1,3,5,9,13,17,21,25,31,41,51,61]:
        x = T.copy()
        x[:,40-n//2:41+n//2] = np.nan
        yield 'missing','bins',n,x


def save(name,rows):
    with (OUT/name).open('w',newline='') as fp:
        w = csv.DictWriter(fp,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def run():
    base,orig = metrics(T)
    print(base,flush=True)
    z = (abs(A[:,None])<=8)&(abs(F-1e10)<=1.6e9)
    rows,fail,raw = [],[],{}
    for name,unit,v,x in experiments():
        try:
            r,inc = metrics(x)
        except ValueError as e:
            print(name,v,str(e),flush=True)
            fail.append(dict(name=name,value=v,error=str(e)))
            continue
        delta = {k:r[k]-base[k] for k in r}
        valid = z & np.isfinite(x)
        cut = db(inc)-db(T)
        raw[name+'_'+str(v)] = np.stack((db(x)-db(T),cut,db(inc)-db(orig)))
        rows.append(dict(name=name,unit=unit,value=v,**delta,
                         cut_p90=np.percentile(abs(cut[valid]),90),
                         cut_pct_bad=100*np.mean(abs(cut[valid])>3),
                         added_p90=np.percentile(abs((db(inc)-db(orig))[valid]),90),
                         raw_p90=np.percentile(abs((db(x)-db(T))[valid]),90)))
    save('sweep.csv',rows)
    if fail:
        save('refused.csv',fail)
    np.savez_compressed(OUT/'errors.npz',az=A,hz=F,**raw)


if __name__=='__main__':
    run()
