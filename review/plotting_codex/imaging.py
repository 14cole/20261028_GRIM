from setup_grid import np, grid, form, axes, peak, point, direct, db, k, C, limits, im
from GRIM_Backend.isar.geometry import blank_unsupported
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME
from scipy.signal import windows
from scipy.optimize import brentq


def compare(a, f, z, b, w, center=0., el=0.):
    x, y = axes(b)
    img = b['complex_image']
    rng = np.random.default_rng(27)
    ij = [np.unravel_index(abs(img).argmax(), img.shape), (len(x)//2,len(y)//2)]
    ij.extend(zip(rng.integers(len(x), size=20),rng.integers(len(y), size=20)))
    err = max(abs(direct(a, f, z, x[i], y[j], el, center, w)-img[i,j]) for i,j in ij)
    print('peak', peak(b), 'max complex error', err)


def checks():
    a = np.linspace(-5,5,81)
    f = np.linspace(9e9,11e9,101)
    z = point(a,f,.5,1,60,amplitude=2j)
    z[15,17] = np.nan
    for win in im._ISAR_WINDOW_NAMES:
        fn = {'Hanning':windows.hann, 'Hamming':windows.hamming, 'Blackman':windows.blackman,
              'Blackman-Harris':windows.blackmanharris, 'Rectangular':np.ones}.get(win, lambda n: windows.kaiser(n,15))
        print(win)
        b = form(grid(a,f,z,60),window=win)
        compare(a,f,z,b,np.outer(fn(len(a)),fn(len(f))),el=60)
    b = form(grid(a,f,z,60))
    for d, kw in [(grid(a,f,z,60,ghz=True,rad=True),{}),
                  (grid(a,f,z.conj(),60,extra=dict(time_convention='-jwt')),{}),
                  (grid(a,f,z,60),dict(flip_x=True,flip_y=True))]:
        t = form(d,**kw)
        print('unit/time/flip',peak(t),np.max(abs(t['complex_image']-(b['complex_image'][::-1,::-1] if kw else b['complex_image']))))
    a = np.arange(361.)
    f = np.linspace(9.9e9,10.1e9,41)
    b = form(grid(a,f))
    x,y = axes(b)
    dx, dy = x[1]-x[0], y[1]-y[0]
    u,v = k(a,f)
    print('resolution', b['sampling'], 2*np.pi/np.ptp(u), 2*np.pi/np.ptp(v))
    for offset in (0,.5):
        z = point(a,f,dx*(15+offset),dy*(9+offset))
        b = form(grid(a,f,z))
        w = np.outer(np.ones(360),np.hanning(len(f)))
        print('offset',offset,'pixels',dx,dy)
        compare(a[:-1],f,z[:-1],b,w)
        if offset == 0:
            body = form(grid(a,f,point(270-a,f,15*dx,9*dy),extra=dict(imaging_coordinate_convention=VEHICLE_FRAME)))
            print('vehicle',peak(body))
            p = form(grid(a,f))
            half = brentq(lambda r: abs(direct(a[:-1],f,z[:-1]*0+1,r,0,weights=w))**2-.5,0,.005)
            print('power FWHM sampled and continuous', p['psf']['range']['power_fwhm'],2*half)
    a = np.linspace(0,360,721)
    f = np.linspace(9e9,11e9,81)
    z = point(a,f,.25,.45)
    ids = np.where((a<=5)|(a>=355))[0]
    b = form(grid(a,f,z),azimuth_indices=ids)
    print('wrap',b['az_values'],peak(b))
    b = form(grid(a,f,z),mode='composite',composite_side=128,half=(.6,.6))
    print('360 composite', peak(b),b['composite'],max(l['span_degrees'] for l in b['composite_sublooks']))


def support():
    for a in (np.linspace(-5,5,81), np.r_[np.arange(-20,0,.125),np.arange(0,20.1,.5)]):
        f = np.linspace(9e9,11e9,101)
        d = grid(a,f)
        for mode in ['coherent','composite']:
            b = form(d,mode=mode,composite_side=128)
            x,y = axes(b)
            visible = np.isfinite(blank_unsupported(b,b['magnitude'].copy()))
            if mode == 'composite' and len(a)>81:
                continue
            t = np.radians(a-(0 if mode=='composite' else a.mean()))
            # Test actual directions against the advertised worst cadence.
            across, along = C/(4*f[-1]*np.radians(np.diff(a).max())), C/(4*np.diff(f).max())
            worst = np.zeros(visible.shape)
            for angle in t:
                s,c = np.sin(angle),np.cos(angle)
                worst = np.maximum(worst,np.maximum(abs(c*x[:,None]-s*y)/across,abs(s*x[:,None]+c*y)/along))
            i,j = np.unravel_index((worst*visible).argmax(),worst.shape)
            print('support',mode,'angles',a.min(),a.mean(),a.max(),'limits',across,along,
                  'excess >1%',np.sum(visible & (worst>1.01)),'of',visible.sum(),
                  'worst',x[i],y[j],worst[i,j], 'hidden <99%',np.sum(~visible & (worst<.99)))


def methods():
    for n in (41,101):
        a = np.linspace(-5,5,n)
        f = np.linspace(9e9,11e9,n)
        L = np.array(limits(a,f))
        for xy in ((0,0),(.8,.45),(0,.9)):
            x,y = L*xy
            z = point(a,f,x,y)
            print(n, x,y)
            for algo in ('auto','accurate','fast'):
                b = form(grid(a,f,z),recon=algo)
                print(algo,peak(b))
    for angle in (60,120):
        a = np.linspace(-angle,angle,241)
        f = np.linspace(9e9,11e9,51)
        z = point(a,f,.16,-.24)
        b = form(grid(a,f,z),recon='accurate',window='Rectangular',half=(.3,.3))
        print(angle,b['resolved_reconstruction'])
        compare(a,f,z,b,1)


if __name__ == '__main__':
    checks()
    support()
    methods()

    # Aperture filter centered at zero with data only on one side.
    a = np.linspace(20,30,81)
    f = np.linspace(9e9,11e9,201)
    b = form(grid(a,f), aperture_center_degrees=0)
    x,y = axes(b)
    v = np.isfinite(blank_unsupported(b,b['magnitude'].copy()))
    across,along = limits(a,f)
    end = np.max(y[v[len(x)//2]])
    print('off-center aperture x=0 shown end, actual limit, projected across, allowed',
          end,min(across/np.sin(np.radians(30)),along/np.cos(np.radians(20))),end*.5,across)
