"""Run from repo root with PYTHONPATH and offscreen Qt as in report."""
import csv
from dataclasses import dataclass, asdict, replace
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
INCH, C = .0254, 299792458.
BASE = ('isolated', 'ring40', 'point10', 'point30')


@dataclass
class Case:
    name: str
    length: float = 24
    half: float = 15
    bw: float = 4
    q: float = 0
    level: float = -np.inf
    distance: float = 20
    phase: float = 0
    snr: float = np.inf
    seed: int = 0
    dx: float = 0          # actual point offset, in
    tilt: float = 0        # linear illumination gradient
    change: float = 0      # background phase drift in degrees
    density: int = 1
    shadow: float = 0      # second line of same size, delay in inches

    def fields(self):
        a = np.linspace(-self.half, self.half, int(4*self.half*self.density)+1)
        f = 1e9*np.linspace(10-self.bw/2, 10+self.bw/2, int(20*self.bw*self.density)+1)
        t = np.deg2rad(a)[:, None]
        u = 2*f/C*self.length*INCH*np.sin(t)
        # Integrate exp(-j*pi*u*z)*(1+tilt*z)/2 for -1<=z<=1
        line = np.sinc(u)
        grad = np.divide(1j*(np.cos(np.pi*u)-line), np.pi*u,
                         out=np.zeros_like(u, complex), where=u != 0)
        truth = (line + self.tilt*grad)/(1+2j*self.q*(f/1e10-1))
        def delay(x, y):
            return np.exp(-4j*np.pi*f*INCH/C*(x*np.sin(t)+y*np.cos(t)))
        pt = delay(0, self.distance)
        bg = 10**(self.level/20)*np.exp(1j*self.phase)*delay(self.dx, self.distance)
        if self.shadow:
            bg += .85*line*delay(0, self.shadow)
        rng = np.random.default_rng(self.seed)
        def noise():
            return (rng.normal(size=u.shape)+1j*rng.normal(size=u.shape))*10**(-self.snr/20)/np.sqrt(2)
        measured = truth+bg+noise()
        ref = bg*np.exp(1j*np.deg2rad(self.change))+noise()
        valid = ((abs(a[:, None]) <= .8*self.half+1e-8) &
                 (abs(f-1e10) <= .4e9*self.bw+1) & (abs(truth) >= 10**(-30/20)))
        return a, f, line, pt, measured, ref, truth, valid


def box(length, margin):
    x, y = (length/2+margin)*INCH, margin*INCH
    return np.array([[-x,-y],[x,-y],[x,y],[-x,y]])


def full(a, f, s, polygon, mode):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.isar.masking import comparison_cuts, image_from_band
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    data = RcsGrid(a, [0.], f, ['VV'], rcs=s[:, None, :, None],
                   units=dict(azimuth='deg', elevation='deg', frequency='Hz'))
    band = form_isar(data, reconstruction='backprojection', aperture_mode=mode,
                     composite_side=128, retain_complex=True)[0][0]
    image = image_from_band(band, dict(dataset=data, pol_idx=0))
    cuts = comparison_cuts(image, polygon, name='cut')
    inc, exc = (cut.rcs[:, 0, :, 0] for _, cut in cuts)
    assert np.allclose(inc+exc, s, atol=1e-11)
    return inc, cuts[0][0].inverse['native_fit']['relative_complex_residual']


def db(x):
    return 20*np.log10(np.maximum(abs(x), 1e-15))


def base():
    return [Case(BASE[0]), Case(BASE[1], q=40), Case(BASE[2], level=10), Case(BASE[3], level=30)]

def cases():
    yield from base()
    for c in base():
        yield replace(c, name=c.name+'_dense', density=2)
        for half in (5, 10, 25):
            yield replace(c, name=f'{c.name}_half{half}', half=half)
        for bw in (1, 2, 6):
            yield replace(c, name=f'{c.name}_bw{bw}', bw=bw)
        for length in (6, 12, 36):
            yield replace(c, name=f'{c.name}_len{length}', length=length)
    for q in (5, 10, 20, 80):
        yield Case(f'ring{q}', q=q)
    for distance in (5, 8, 12, 16, 20, 24, 32, 40):
        for level in (-10, 0, 10, 20, 30):
            for k in range(4):
                if distance == 20 and level in (10,30) and k == 0:
                    continue
                yield Case(f'point{level}_d{distance}_k{k}', level=level, distance=distance, phase=k*np.pi/2)
    for snr in (15, 25, 35, 45):
        for seed in range(5):
            for c in base()[:3]:
                yield replace(c, name=f'{c.name}_snr{snr}_{seed}', snr=snr, seed=seed)
    for dx in (.01, .05, .25, 1):
        yield Case(f'miss{dx}', level=30, dx=dx)
    for tilt in (.25, .75, 1):
        yield Case(f'tilt{tilt}', tilt=tilt)
    for change in (.01,.1,1):
        yield Case(f'drift{change}', change=change, level=30)
    for shadow in (.01, .1, 1, 2):
        yield Case(f'shadow{shadow}', shadow=shadow)
    for i in range(40):
        # Fixed holdout distribution, not used in the decision rule.
        rng = np.random.default_rng(900+i)
        yield Case(f'hold{i}', length=rng.uniform(10,30), q=rng.uniform(0,50),
                   distance=rng.uniform(7,28), level=rng.uniform(-5,30),
                   snr=rng.uniform(20,50), seed=250+i, phase=rng.uniform(0,2*np.pi))


def fit(s, line, pt):
    # Orthogonalize line against point at each frequency. Estimate *both*
    # coefficients as complex, with no constraint across frequency.
    def dot(x,y):
        return (x.conj()*y).sum(axis=0)
    orth = line-pt*dot(pt,line)/len(s)
    energy = dot(orth,orth).real
    pred = line*(dot(orth,s)/energy)
    point = pt*dot(pt,s-pred)/len(s)
    rms = np.linalg.norm(s-pred-point, axis=0)/np.sqrt(len(s)-2)
    # Nominal upper radius for complex white noise. Model errors can be coherent.
    radius = 2*abs(line)*rms/np.sqrt(energy)
    return pred, radius, point


def risk(inc, pred, radius):
    # Bound |20 log10 |inc/truth|| if truth falls in the predicted disk.
    hi, lo = abs(pred)+radius, np.maximum(abs(pred)-radius,0)
    return np.maximum(db(inc)-db(lo), db(hi)-db(inc))


def write(file, rows):
    with (OUT/file).open('w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def run():
    from GRIM_Backend.isar.mask_operator import PolarFit
    from time import perf_counter
    rows, checks, grid = [], [], {}
    saved = {}
    for n,c in enumerate(cases()):
        a,f,l,p,s,r,g,v = c.fields()
        if n%20==0:
            print(n, c.name, flush=True)
        start = perf_counter()
        pred,rad,point = fit(s,l,p)
        elapsed = perf_counter()-start
        start = perf_counter()
        key = c.half,c.bw,c.density
        if key not in grid:
            grid[key] = PolarFit(a,f)
        op = grid[key]
        amp = abs(s).max()
        sol = op.solve((s/amp).ravel())
        def forward(weights):
            return op.matvec(weights).reshape(s.shape)*op.normalization*amp
        residual = np.linalg.norm(forward(sol[0])-s)/np.linalg.norm(s)
        assert residual <= .001 and sol[1] not in (3,6)
        solve_time = perf_counter()-start
        for m in [1,2,3,4,6,8,12]:
            inc = forward(sol[0]*op.share_inside(box(c.length,m)).ravel())
            if c.name in BASE and m==4:
                for mode in ['coherent','composite']:
                    actual, err = full(a,f,s,box(c.length,m),mode)
                    checks.append(dict(name=c.name, mode=mode, fit_pct=err*100,
                                       max_complex_difference=abs(inc-actual).max(),
                                       passed_pct=100*np.mean(abs(db(actual[v])-db(g[v]))<=3)))
                    assert np.allclose(inc,actual,atol=2e-4)
            bound = risk(inc,pred,rad)
            if m==4 and (c.name in BASE or c.name in ('shadow0.01','miss0.05','drift0.1','isolated_snr25_0')):
                for field,val in dict(az_deg=a,f_Hz=f,truth=g,observed=s,cut=inc,model=pred,
                                      subtract=s-r,scored=v,risk_dB=bound).items():
                    saved[c.name+'_'+field] = val
            for method,x in [('cut',inc)]+([('joint',pred),('difference',s-r)] if m==4 else []):
                e = db(x)-db(g)
                z = abs(e[v])
                broad = abs(e[len(a)//2,v[len(a)//2]])
                safe = (bound[v]<=3) if method=='cut' else np.zeros(z.shape,bool)
                rows.append(dict(**asdict(c),margin=m,method=method,fit_pct=residual*100,
                                 scored=len(z), within3_pct=100*np.mean(z<=3),
                                 over1_pct=100*np.mean(z>1),over5_pct=100*np.mean(z>5),
                                 median_abs_db=np.median(z),p90_abs_db=np.percentile(z,90),
                                 worst_abs_db=z.max(), broadside_median_abs_db=np.median(broad),
                                 safe=safe.sum(),false_safe=(safe&(z>3)).sum(),
                                 unsafe_missed=((~safe)&(z<=3)).sum(),
                                 risk_covers=((bound[v]+1e-9)>=z).sum() if method=='cut' else '',
                                 joint_ms=elapsed*1000,fit_ms=solve_time*1000))
        if n%25==3:
            write('summary.csv',rows)
    write('summary.csv',rows)
    write('paths.csv',checks)
    np.savez_compressed(OUT/'samples.npz',**saved)


if __name__ == '__main__':
    run()
