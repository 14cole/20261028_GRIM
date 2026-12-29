"""i_rand2.py SEED SECONDS OUT: more kinds of rounded files, compared with the file of exact positions."""
import sys, time, pickle, numpy as np
from kit import *
from i_rand import sample
def case(seed, n):
    rng = np.random.default_rng([seed, n]); info = {}
    kind = str(rng.choice(['desc', 'mhz', 'circle', 'repeat', 'nan', 'elev', 'float32 store', 'seam', 'fine decimals', 'mhz float32', 'half cut']))
    step = float(rng.choice([1/3, 1/7, .7, .15, .35, .125, 1/6, 2/3, .45, 360/1024, 360/512, rng.uniform(.06, .7)])); units = {}; el = 0.
    count = int(rng.integers(12, 220)); start = float(rng.choice([-180., 0., -20., 350., rng.uniform(-180, 180)]))
    if kind == 'circle': step = float(rng.choice([1/3, 2/3, 360/512, 360/700, .75, 1.25, 360/1000, 360/810])); count = int(round(360/step)) + int(rng.random() < .6); start = float(rng.choice([0., -180.]))
    if kind == 'seam': start = 360 - step*rng.integers(3, count-3); 
    taz = start + step*np.arange(count); nf = int(rng.integers(20, 70)); fst = float(rng.choice([4/255, 4/511, .0125, .0333333, .0625, rng.uniform(.008, .05)])); tf = float(rng.choice([2., 8., 9.])) + fst*np.arange(nf)
    dec = next(d for d in range(6) if 10.**-d <= .95*step); fdec = next(d for d in range(1, 7) if 10.**-d <= .95*fst)
    if rng.random() < .3: dec += 1
    if rng.random() < .3: fdec += 1
    az, f = np.round(taz, dec), np.round(tf, fdec)
    if kind == 'fine decimals': az, f = np.round(taz, 5), np.round(tf, 6)
    if kind == 'seam': az = np.round(np.where(taz >= 360, taz-360, taz), dec)
    if kind == 'float32 store': az, f = az.astype(np.float32), f.astype(np.float32)
    if kind in ('mhz', 'mhz float32'): f = np.round(tf*1e3, max(fdec-3, 0)); units['frequency'] = 'MHz'; tf = tf
    if kind == 'mhz float32': f = f.astype(np.float32); az = az.astype(np.float32)
    if kind == 'elev': el = 35.
    info.update(kind=kind, step=step, dec=dec, start=start, n=count, fst=fst, fdec=fdec, nf=nf, f0=tf[0])
    return rng, info, taz, tf, az, f, units, el
if __name__ == '__main__':
    seed, secs, out = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]; res = {}; end = time.time() + secs; n = 0
    while time.time() < end:
        rng, info, taz, tf, az, f, units, el = case(seed, n); n += 1; kind = info['kind']
        if len(np.unique(az)) != len(taz) or len(np.unique(f)) != len(tf): continue
        lx = C0/(4*tf[-1]*1e9*np.radians(info['step'])*np.cos(np.radians(el))); ly = C0/(4*np.median(np.diff(tf))*1e9*np.cos(np.radians(el)))
        half = float(rng.uniform(.3, .7))*min(lx, ly, 6.); r = half*np.sqrt(rng.random(3)); t = rng.uniform(0, 2*np.pi, 3)
        pts = [(a*np.cos(b), a*np.sin(b), g) for a, b, g in zip(r, t, (0., -6., -12.))]
        F = field(pts, taz, tf, el); taz2 = np.where(taz >= 360, taz-360, taz) if kind == 'seam' else taz
        recon = str(rng.choice(['auto', 'auto', 'auto', 'fast', 'accurate'])); ap = str(rng.choice(['auto', 'coherent'])); info.update(recon=recon, ap=ap)
        if kind == 'nan': F[rng.random(F.shape) < .02] = np.nan; F[:, rng.integers(0, F.shape[1])] = np.nan
        def ordered(a, F):
            if kind == 'desc': return a[::-1], F[::-1]
            if kind == 'seam': o = np.argsort(a); return a[o], F[o]
            return a, F
        e = {'info': info}; g = np.linspace(-half*1.05, half*1.05, 101); X, Y = np.meshgrid(g, g, indexing='ij'); els = [el] if kind != 'elev' else [0., el]; kw = dict(reconstruction=recon, aperture_mode=ap)
        def make(a, fr, u):
            a, G = ordered(a, F)
            if kind == 'elev': return grid(a, els, fr, np.stack([G*0+1, G], 1)[..., None], units=u)
            return grid(a, el, fr, G, units=u)
        if kind == 'elev': kw['elevation_index'] = 1
        for key, a, fr, u in (('img', az, f, units), ('ref', taz2, tf, {})):
            if key == 'ref' and len(sys.argv) < 5: continue
            try:
                bs = image(make(a, fr, u), **kw); e[key] = [sample(b, X, Y).astype(np.float32) for b in bs]; e['lim' if key == 'img' else 'rlim'] = [b['supported_area']['limits'] if b.get('supported_area') else None for b in bs]
            except Exception as ex: e['err' if key == 'img' else 'referr'] = str(ex)[:200]
        res[n-1] = e
    pickle.dump(res, open(out, 'wb')); print(len(res), 'cases of', n, 'errors', [(k, r.get('err'), r['info']['kind']) for k, r in res.items() if 'err' in r][:4])
