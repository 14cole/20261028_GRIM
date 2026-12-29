"""i_rand.py SEED SECONDS OUT KIND: random files (KIND rounded|exact), image sampled on a fixed grid of places; same cases in every version."""
import sys, time, pickle, numpy as np
from kit import *
seed, secs, out, kind = (int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else (0, 0, "", "rounded")
def case(n):
    rng = np.random.default_rng([seed, n])
    info = {}
    # azimuth: true positions
    span = rng.choice([4, 8, 12, 18, 30, 60]); step = float(rng.choice([.05, .1, 1/7, .7, 1/3, .15, .35, .125, 1/6, .0333, .2, .25, 360/1024, 360/2048, .3, rng.uniform(.04, .8)]))
    count = int(min(max(span/step, 6), 260)); start = float(rng.choice([-180., 0., -span/2, 90-span/2, 355., rng.uniform(-180, 360), -179.95]))
    az = start + step*np.arange(count)
    shape = str(rng.choice(['plain', 'plain', 'gap', 'missing', 'two steps', 'jitter', 'two runs', 'repeat360'] if kind == 'exact' else ['plain', 'plain', 'plain', 'gap', 'missing', 'two steps', 'two runs', 'rad', 'f32']))
    if shape == 'gap' and count > 20: a = rng.integers(5, count-10); az = np.delete(az, np.arange(a, min(a+rng.integers(1, count//3), count-4)))
    if shape == 'missing' and count > 12: k = rng.random(len(az)) > rng.uniform(.01, .3); k[0] = k[-1] = True; az = az[k]
    if shape == 'two steps' and count > 16: k = count//2; az = np.r_[az[:k], az[k-1] + step*float(rng.choice([2, 3, .5, 1.5]))*np.arange(1, count-k)]
    if shape == 'jitter': az = az + step*rng.uniform(.01, .2)*rng.uniform(-1, 1, len(az))
    if shape == 'two runs': az = np.sort(np.r_[az, az + step*float(rng.choice([.25, 1/3, .4, .5, rng.uniform(.1, .9)]))])[:260]
    # frequency
    nf = int(rng.integers(24, 90)); fstep = float(rng.choice([.02, .025, .0333333, .01, .05, 4/255, 4/511, .0625, rng.uniform(.008, .06)])); f0 = float(rng.choice([8., 2., 9., 10.123, 16.])); f = f0 + fstep*np.arange(nf)
    info.update(shape=shape, step=step, n=len(az), start=start, fstep=fstep, nf=nf, f0=f0)
    true_az, true_f = az.copy(), f.copy(); units = {}
    if kind == 'rounded':
        which = str(rng.choice(['az', 'f', 'both'])); info['which'] = which
        if which != 'f' and shape != 'rad':
            d = int(rng.integers(0, 4)); 
            while 10.**-d > .9*step: d += 1
            az = np.round(az, d); info['az_dec'] = d
        if shape == 'rad':
            r = np.radians(true_az); d = 3
            while 10.**-d > .9*np.radians(step): d += 1
            r = np.round(r, d); units['azimuth'] = 'rad'; az = r; info['rad_dec'] = d
        if which != 'az':
            d = int(rng.integers(1, 4))
            while 10.**-d > .9*fstep: d += 1
            f = np.round(f, d); info['f_dec'] = d
        if shape == 'f32': az = az.astype(np.float32).astype(float); f = f.astype(np.float32).astype(float)
    return rng, info, true_az, true_f, az, f, units
def sample(b, X, Y):
    x, y = np.asarray(b['x_range']), np.asarray(b['y_range']); m = np.asarray(b['magnitude'], float)
    from scipy.ndimage import map_coordinates
    i = (X - x[0])/(x[1]-x[0]); j = (Y - y[0])/(y[1]-y[0])
    return map_coordinates(np.nan_to_num(m), [i, j], order=1, mode='constant', cval=np.nan)
if __name__ == '__main__':
    res = {}; end = time.time() + secs; n = 0
    while time.time() < end:
        rng, info, taz, tf, az, f, units = case(n); n += 1
        if len(np.unique(az)) != len(taz) or len(np.unique(f)) != len(tf): continue
        center = (taz[0] + taz[-1])/2; sp = np.ptp(taz)
        lx = C0/(4*tf[-1]*1e9*np.radians(np.median(np.diff(taz)))); ly = C0/(4*np.median(np.diff(tf))*1e9)
        half = float(rng.uniform(.3, .9))*min(lx, ly, 12.); r = half*np.sqrt(rng.random(3)); t = rng.uniform(0, 2*np.pi, 3)
        pts = [(a*np.cos(b), a*np.sin(b), g) for a, b, g in zip(r, t, (0., -6., -12.))]
        F = field(pts, taz, tf); recon = str(rng.choice(['auto', 'auto', 'fast', 'accurate'])); ap = str(rng.choice(['auto', 'coherent'])); info.update(recon=recon, ap=ap, half=half)
        e = {'info': info}
        g = np.linspace(-half*1.05, half*1.05, 121); X, Y = np.meshgrid(g, g, indexing='ij')
        try:
            bs = image(grid(az, 0., f, F, units=units), reconstruction=recon, aperture_mode=ap)
            e['img'] = [sample(b, X, Y).astype(np.float32) for b in bs]; e['lim'] = [b['supported_area']['limits'] if b.get('supported_area') else None for b in bs]
        except Exception as ex: e['err'] = str(ex)[:160]
        if kind == 'rounded' and len(sys.argv) > 5:
            try:
                bs = image(grid(taz, 0., tf, F), reconstruction=recon, aperture_mode=ap); e['ref'] = [sample(b, X, Y).astype(np.float32) for b in bs]; e['rlim'] = [b['supported_area']['limits'] if b.get('supported_area') else None for b in bs]
            except Exception as ex: e['referr'] = str(ex)[:160]
        res[n-1] = e
    pickle.dump(res, open(out, 'wb')); print(kind, len(res), 'cases of', n, 'errors', sum('err' in e for e in res.values()))
