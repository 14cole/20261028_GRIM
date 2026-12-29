"""External comparison. Point EXT at a RITSAR checkout via the argument."""
from pathlib import Path
import sys
import csv

import numpy as np
from scipy.io import loadmat

C = 299792458.
OUT = Path(__file__).parent
EXT = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(EXT))
from ritsar import imgTools


class Count(int):
    """RITSAR uses Python 2 integer division in two midpoint subscripts."""
    def __truediv__(self, other):
        return int(self)//other


def load():
    folder = EXT / "examples/data/AFRL/pass1/HH"
    files = [loadmat(p, simplify_cells=True)["data"] for p in sorted(folder.glob("*.mat"))]
    assert len(files) == 4
    f = files[0]["freq"].astype(float)
    assert all(np.array_equal(file["freq"], f) for file in files)
    def cat(key):
        return np.concatenate([file[key] for file in files]).astype(float)
    z = np.vstack([file["fp"].T for file in files]).astype(complex)
    count = 2*(len(z)//2)
    theta = cat("th")[:count]
    mid = np.mean(theta[[0,-1]])
    s, c = np.sin(np.radians(mid)), np.cos(np.radians(mid))
    pos = np.column_stack([s*cat("x")-c*cat("y"), -c*cat("x")-s*cat("y"), cat("z")])
    az = np.linspace(theta[0],theta[-1],count)-mid
    return az, np.linspace(f[0],f[-1],len(f)), cat("phi")[:count].mean(), z[:count], pos[:count]


def rit(phase, f, pos, x, y, oversample, align):
    # Supply even length counts as in RITSAR's original integer division.
    m,n = phase.shape
    assert m%2 == n%2 == 0
    k = 4*np.pi*f/C
    p = dict(npulses=Count(m), nsamples=Count(n), k_r=k, pos=pos,
             delta_r=C/(2*n*np.mean(np.diff(f))))
    if align:
        fft_len = 2**(int(np.log2(n*oversample))+1)
        half_bin = p["delta_r"]*n/(2*fft_len)
        p["delta_r"] *= (fft_len-1)/fft_len
        phase = phase*np.exp(-1j*(k-k[n//2])*half_bin)
    xx,yy = np.meshgrid(x,y)
    plane = dict(u=x,v=y,pixel_locs=np.vstack([xx.ravel(),yy.ravel(),np.zeros(xx.size)]))
    raw = imgTools.backprojection(phase/k, p, plane, taylor=0, upsample=oversample, prnt=False)
    return np.abs(raw[::-1,:].T)/(m*n)


def direct(phase, f, pos, x, y, plane=False):
    # Exact sphere propagation, evaluated only at selected check pixels.
    r = np.linalg.norm(pos,axis=1)
    out = []
    for a,b in zip(x,y):
        dr = (pos @ [a,b,0])/r if plane else r-np.linalg.norm(pos-[a,b,0],axis=1)
        out.append(abs((phase*np.exp(-4j*np.pi/C*dr[:,None]*f)).mean()))
    return np.array(out)


def db(a):
    return 20*np.log10(np.maximum(abs(a),1e-25))


def metrics(name, a,b, x,y, cutoff):
    mask = b>=b.max()*10**(cutoff/20)
    d = np.abs(db(a[mask])-db(b[mask]))
    i,j = np.unravel_index(a.argmax(),a.shape)
    k,l = np.unravel_index(b.argmax(),b.shape)
    return [name,cutoff,len(d),*(round(float(v),7) for v in
        (db(a.max()/b.max()),x[i]-x[k],y[j]-y[l],np.median(d),np.quantile(d,.95),
         d.max(),100*np.mean(d>.1),100*np.mean(d>1),100*np.mean(d>3),100*np.mean(d>=5)))]


def run():
    az,f,el,z,pos = load()
    print(z.shape,az[[0,-1]],f[[0,-1]],el)
    ce,se = np.cos(np.radians(el)),np.sin(np.radians(el))
    theta = np.radians(az)
    unit = np.column_stack([-np.sin(theta)*ce,-np.cos(theta)*ce,np.full(len(az),se)])
    far = 1e7*unit
    point = np.exp(4j*np.pi/C*(unit @ [.75,-1.25,0])[:,None]*f)
    rows=[]
    maps=[]
    tests=[]
    geometry=[]
    for name,phase in (("point",point),("gotcha",z)):
        from GRIM_Backend.datasets.grid import RcsGrid
        from GRIM_Backend.plotting.modes.isar_mode import form_isar
        grid = RcsGrid(az,[el],f,["HH"],rcs=phase[:,None,:,None],
                       units=dict(azimuth="deg",elevation="deg",frequency="Hz"))
        band = form_isar(grid,reconstruction="backprojection",window="Rectangular",
                         aperture_mode="coherent",scene_half_extent_m=(5,5))[0][0]
        x,y = band["x_range"],band["y_range"]
        a = band["magnitude"].astype(float)
        i,j = np.unravel_index(a.argmax(),a.shape)
        print(name,a.shape,x[i],y[j],db(a.max()))
        if name=="point":
            assert abs(x[i]-.75) < np.diff(x)[0] and abs(y[j]+1.25)<np.diff(y)[0]
            centered = RcsGrid(az,[el],f,["HH"],rcs=np.ones_like(point)[:,None,:,None],
                               units=dict(azimuth="deg",elevation="deg",frequency="Hz"))
            ref = form_isar(centered,reconstruction="backprojection",window="Rectangular",
                                      aperture_mode="coherent",scene_half_extent_m=(5,5))[0][0]
            direct_peak = (phase*np.exp(-4j*np.pi/C*(unit @ [x[i],y[j],0])[:,None]*f)).mean()
            with (OUT/"point.csv").open("w",newline="") as handle:
                writer = csv.writer(handle,lineterminator="\n")
                writer.writerow(["x_m","y_m","pixel_x_m","pixel_y_m","expected_pixel_db","actual_pixel_db"])
                writer.writerow([.75,-1.25,x[i],y[j],db(direct_peak),db(a.max())])
                writer.writerow([0,0,0,0,0,db(ref["magnitude"].max())])
        for posname,position in ([("far",far),("track",pos)] if name=="gotcha" else [("far",far)]):
            for oversample,align in ((5,False),(20,False),(20,True)):
                b = rit(phase,f,position,x,y,oversample,align)
                label = f"{name}_{posname}_{oversample}" + ("_bins" if align else "")
                if name=="gotcha" and (posname=="far" or align):
                    maps.append(np.where(b>=.1*b.max(), db(a)-db(b), np.nan))
                for cutoff in (-10,-20,-30):
                    rows.append(metrics(label,a,b,x,y,cutoff))
                print(rows[-2])
            # Spread across the bright pixels, plus the brightest.
            pairs = np.argwhere(b >= .1*b.max())
            ij = pairs[np.linspace(0,len(pairs)-1,50,dtype=int)]
            worst = np.unravel_index(np.argmax(np.where(b>=.1*b.max(),abs(db(a)-db(b)),0)),b.shape)
            worst30 = np.unravel_index(np.argmax(np.where(b>=10**(-1.5)*b.max(),abs(db(a)-db(b)),0)),b.shape)
            ii,jj = np.vstack((ij,np.unravel_index(b.argmax(),b.shape),worst,worst30)).T
            check = direct(phase,f,position,x[ii],y[jj])
            if posname=="track":
                radii = np.linalg.norm(pos,axis=1)[:,None]
                fixed = unit*radii
                choices = [(fixed,True),(fixed,False),(pos,True)]
                errors = [db(direct(phase,f,origin,x[ii],y[jj],plane)/check)
                          for origin,plane in choices]
                for idx in range(len(ii)):
                    geometry.append([x[ii[idx]],y[jj[idx]],*(e[idx] for e in errors),
                                     db(a[ii[idx],jj[idx]]/check[idx]),db(b[ii[idx],jj[idx]]/check[idx])])
            tests.append([label,len(ii),np.max(abs(db(a[ii,jj]/check))),
                          np.max(abs(db(b[ii,jj]/check))),
                          db(a[ii[-1],jj[-1]]/check[-1]),db(b[ii[-1],jj[-1]]/check[-1]),
                          x[ii[-1]],y[jj[-1]]])
    with (OUT/"geometry.csv").open("w",newline="") as h:
        writer = csv.writer(h,lineterminator="\n")
        writer.writerow(["x_m","y_m","fixed_plane_db","fixed_sphere_db","track_plane_db",
                         "grim_db","ritsar_db"])
        writer.writerows(geometry)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(2,2,figsize=(9,7),layout="constrained",sharex=True,sharey=True)
    for ax,err,title in zip(axes.ravel(),maps,("4,096 FFT bins","16,384 FFT bins",
                                             "16,384 bins, aligned","Aligned, actual trajectory")):
        im=ax.pcolormesh(x,y,err.T,vmin=-1,vmax=1,cmap="RdBu_r",shading="nearest")
        ax.set_aspect("equal")
        ax.set_title(title)
        ax.set_xticks([-4,-2,0,2,4])
    fig.colorbar(im,ax=axes,label="GRIM minus RITSAR (dB)",extend="both")
    fig.supylabel("Away (m)")
    fig.supxlabel("Across (m)")
    fig.suptitle("GOTCHA HH  •  Difference above −20 dB of the reference peak")
    fig.savefig(OUT/"residuals.png",dpi=140)
    with (OUT/"images.csv").open("w",newline="") as h:
        writer = csv.writer(h,lineterminator="\n")
        writer.writerow("case,floor_db,n,peak_delta_db,peak_dx_m,peak_dy_m,median_abs_db,p95_abs_db,max_abs_db,pct_gt_0.1,pct_gt_1,pct_gt_3,pct_ge_5".split(","))
        writer.writerows(rows)
    with (OUT/"direct.csv").open("w",newline="") as h:
        writer = csv.writer(h,lineterminator="\n")
        writer.writerow(["case","n","max_grim_vs_direct_db","max_ritsar_vs_direct_db",
                         "worst30_grim_vs_direct_db","worst30_ritsar_vs_direct_db","x_m","y_m"])
        writer.writerows(tests)


if __name__=="__main__":
    run()
