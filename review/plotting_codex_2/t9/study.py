"""Difficult sweeps. Run from repository root with PYTHONPATH set."""
from pathlib import Path
import csv
import time
import tracemalloc
import numpy as np
from methods import (
    C, current, alternative, phase, taper, ideal_axes, withheld, direct, fast,
)
from scenes import scene, POINT, PAIR, EDGE

HERE = Path(__file__).resolve().parent
DX = C/(4*1e10*np.sin(np.radians(12)))
DY = C/(2*4e9)
METHODS = ['GRIM','equal','rows','DCF','LS','LS-wide']


def db(amplitude):
    return float(20*np.log10(max(float(amplitude),1e-12)))


def width(axis, profile, idx):
    level = profile[idx]/np.sqrt(2)
    def crossing(x,y):
        hit = np.where(y < level)[0]
        if len(hit) == 0:
            return float('nan')
        j = hit[0]
        return x[j-1]+(level-y[j-1])*(x[j]-x[j-1])/(y[j]-y[j-1])
    return 1e3*(crossing(axis[idx:],profile[idx:])-crossing(axis[idx::-1],profile[idx::-1]))


def metrics(info, mode, x, y, values, ref, points):
    rows = []
    for j in ([None] if mode=='ISAR' else range(len(x))):
        z, ideal = (values,ref) if j is None else (values[j],ref[j])
        far = np.isfinite(z)
        rec = dict(info, az_deg='' if j is None else x[j])
        for n,(xx,yy,amp) in enumerate(points):
            if j is None:
                d2 = ((x[:,None]-xx)/DX)**2+((y-yy)/DY)**2
            else:
                theta = np.radians(x[j])
                d2 = ((y-xx*np.sin(theta)-yy*np.cos(theta))/DY)**2
            far &= d2>9.
            search = d2 <= 1
            peak = np.nanmax(z[search])
            target = np.max(ideal[search])
            key = 'weak' if n else 'main'
            rec[key+'_dB'] = db(peak)
            rec[key+'_vs_ideal_dB'] = db(peak)-db(target)
            if n == 0:
                if j is None:
                    u,v = np.unravel_index(np.nanargmax(np.where(search,z,np.nan)),z.shape)
                    rec['width_x_mm'] = width(x,z[:,v],u)
                    rec['width_y_mm'] = width(y,z[u],v)
                else:
                    v = np.nanargmax(np.where(search,z,np.nan))
                    rec['width_y_mm'] = width(y,z,v)
        rec['outside_dB'] = db(np.nanmax(z[far]))
        rec['max_abs_magnitude_error_dB'] = db(np.nanmax(abs(z-ideal)))
        rows.append(rec)
    return rows


def conditions(mode):
    edge = EDGE if mode=="ISAR" else [(.05,1.1,1.)]
    yield 'uniform','uniform',POINT,0.,1
    yield 'complete','complete',POINT,0.,1
    yield 'missing','missing',POINT,0.,20
    if mode=='ISAR':
        yield 'mixed_axes','axes',POINT,0.,5
    yield 'hole','hole',POINT,0.,1
    yield 'noise','missing',POINT,.1,6
    yield 'outside','missing',edge,0.,6
    yield 'pair','missing',PAIR,0.,10
    yield 'weak_outside','missing',[(0.,0.,1.),(*edge[0][:2],.1j)],0.,6
    if mode == 'range':
        yield 'far','missing',[(0.,0.,1.),(.05,1.91,.05j)],0.,6


def export(path, rows):
    with (HERE/path).open('w',newline='') as f:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        out = csv.DictWriter(f,keys,lineterminator='\n')
        out.writeheader()
        for r in rows:
            out.writerow({k:(f'{v:.7g}' if isinstance(v,(float,np.floating)) else v)
                          for k,v in r.items()})


def stats():
    rows, pictures = [], {}
    for mode in ['ISAR','range']:
        ref_cache = {}
        for case,label,points,noise,seeds in conditions(mode):
            print(mode,case,flush=True)
            for seed in range(seeds):
                a,f,h = scene(mode,label,seed,points,noise)
                x,y,now = current(mode,a,f,h)
                assert np.all(np.isfinite(now))
                at,ft = ideal_axes(mode,a,f)
                key = (tuple(points), x.tobytes(), y.tobytes(), at.tobytes(), ft.tobytes())
                if key not in ref_cache:
                    raw = phase(at,ft,points)
                    win = taper(mode,at,ft)
                    ideal = direct(mode,at,ft,raw,x,y,win)
                    assert abs(fast(mode,at,ft,raw,x,y,win)-ideal).max() < 1e-5
                    ref_cache[key] = ideal
                ideal = ref_cache[key]
                cv = withheld(mode,a,f,h)
                bundle = dict(mode=mode, case=case, seed=seed, holdout=cv,
                              measured=int(np.isfinite(h).sum()))
                methods = {"ideal":ideal,"GRIM":now}
                for name in METHODS[1:]:
                    methods[name] = alternative(name,mode,a,f,h,x,y)
                for name, data in methods.items():
                    rows.extend(metrics(dict(bundle,method=name),mode,x,y,data,ideal,points))
                if case in ['missing','outside'] and seed==1:
                    pictures[mode,case] = x,y,methods
    export('scores.csv',rows)
    draw(pictures)


def benchmark():
    timings = []
    for mode in ['ISAR','range']:
        a,f,h = scene(mode,'missing',1)
        x,y,_ = current(mode,a,f,h)
        def call(name):
            if name=='GRIM':
                return current(mode,a,f,h)
            if name=='holdout':
                return withheld(mode,a,f,h)
            return alternative(name,mode,a,f,h,x,y)
        for method in METHODS+['holdout']:
            call(method)
            clocks = []
            for _ in range(7):
                start = time.perf_counter()
                call(method)
                clocks.append(1000*(time.perf_counter()-start))
            tracemalloc.start()
            call(method)
            _,peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            timings.append(dict(mode=mode,method=method,median_ms=np.median(clocks),
                                min_ms=min(clocks),max_ms=max(clocks),allocated_MiB=peak/2**20))
    export("timings.csv",timings)


def draw(store):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    fig, axs = plt.subplots(2,3,figsize=(12,7),layout="constrained")
    for ax,name in zip(axs[0],['GRIM','rows','LS']):
        x,y,out = store['ISAR','missing']
        img = ax.imshow(20*np.log10(np.maximum(out[name].T,1e-6)),vmin=-55,vmax=0,
                        extent=[x[0],x[-1],y[0],y[-1]], origin="lower",cmap="inferno")
        ax.set_xlabel("Cross-range (m)")
        ax.set_title(dict(GRIM="GRIM",rows="Normalize each look",LS="Spectral fit")[name])
    axs[0,0].set_ylabel("Downrange (m)")
    fig.colorbar(img,ax=axs[0],label="dB relative to unit point",shrink=.85)
    for ax,(case,span) in zip(axs[1],[('missing',(-2.25,2.25)),('missing',(-.1,.45)),('outside',(-2.25,2.25))]):
        x,y,out = store['range',case]
        for name,color in [('GRIM','#92371f'),('LS','#007575'),('ideal','#111827')]:
            ax.plot(y,20*np.log10(np.maximum(out[name][16],1e-6)),color=color,
                    label={'GRIM':'GRIM','LS':'Spectral fit','ideal':'Complete sweep'}[name],
                    lw=1.5,ls='--' if name=='ideal' else '-')
        ax.set(xlim=span,ylim=(-65,3),xlabel="Downrange (m)")
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.2)
    axs[1,0].set_ylabel("dB relative to unit point")
    axs[1,0].set_title("Jittered frequencies, 0°")
    axs[1,1].set_title("Same profile near the point")
    axs[1,2].set_title("Point outside assumed ±0.45 m")
    axs[1,0].legend(fontsize=8,loc='upper left')
    fig.suptitle("One unit point with 3% random dropouts    •    Joined ISAR above, range profiles below")
    fig.savefig(HERE/'points.png',dpi=140)
    plt.close(fig)


if __name__=='__main__':
    stats()
    benchmark()
    from summarize import summarize
    summarize()
    from controls import controls
    controls()
