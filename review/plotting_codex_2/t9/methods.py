"""GRIM baselines, independent truth and experimental approaches."""
import numpy as np
from scipy.linalg import solve
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
from GRIM_Backend.isar.backprojection import PolarSum

C = 299792458.
WAVE = 4*np.pi/C


def phase(a, f, points):
    t = np.radians(a)[:,None]
    return sum(z*np.exp(-1j*WAVE*f*(x*np.sin(t)+y*np.cos(t))) for x,y,z in points)


def grid(a,f,h):
    return RcsGrid(a,[0.],f,["VV"],rcs=h[:,None,:,None],
                   units=dict(azimuth="deg",elevation="deg",frequency="Hz"))


def current(mode, a, f, h):
    data = grid(a,f,h)
    if mode == "ISAR":
        b = form_isar(data, reconstruction="backprojection", aperture_mode="coherent",
                      aperture_center_degrees=0., scene_half_extent_m=(.44,.45))[0][0]
        return b["x_range"], b["y_range"], b["magnitude"]
    p = PlotPlan("sheet", data, (np.arange(len(a)), [0], np.arange(len(f)), [0]))
    r = PlotRequest("az_vs_range", data, (p,), scale="linear",
                    options=dict(window="Hanning",unit_scale=1.),selectors=dict(azimuth=a))
    b = prepare_azimuth_range(r).items[0]
    return b["az_values"], b["range_axis"], np.sqrt(b["display"])


def direct(mode, a, f, h, x, y, weights):
    """Brute force for the control and reference, on the program's pixel grid."""
    if mode == "ISAR":
        theta = np.radians(a)[:,None]
        left = np.exp(1j*WAVE*np.outer(x, np.sin(theta)*f))
        right = np.exp(1j*WAVE*np.outer(np.cos(theta)*f, y))
        return abs((left*(h*weights).ravel()) @ right)/weights.sum()
    return abs((h*weights) @ np.exp(1j*WAVE*np.outer(f,y)))/weights.sum(axis=1)[:,None]


def fast(mode, a, f, h, x, y, weights):
    if mode == "range":
        return direct(mode,a,f,h,x,y,weights)
    acc = PolarSum(x,y,WAVE,(0.,(f[0]+f[-1])/2))
    acc.add(h*weights,np.radians(a),f)
    return abs(acc.image(workers=1))/weights.sum()


def ideal_axes(mode,a,f):
    return (a if mode=="range" else np.linspace(a[0],a[-1],len(a)),
            np.linspace(f[0],f[-1],len(f)))


def hann(axis):
    return np.sin(np.pi*(axis-axis[0])/np.ptp(axis))**2


def taper(mode,a,f):
    w = np.broadcast_to(hann(f),(len(a),len(f)))
    return w*hann(a)[:,None] if mode=="ISAR" else w


def density(mode, a, f, valid):
    """12 normalized iterations, separable Gaussian in look and frequency."""
    def kernel(u):
        width = np.percentile(np.diff(u),95)
        return np.exp(-.5*((u[:,None]-u)/width)**2)
    wf = kernel(f)
    wa = kernel(a) if mode == "ISAR" else None
    w = valid.astype(float)
    for _ in range(12):
        norm = w@wf
        if wa is not None:
            norm = wa@norm
        w /= np.maximum(norm, 1e-12)
    return w


def estimate(t, new, h, support, ridge):
    """Regularized spectral completion on each row. Cache identical masks per call."""
    train = np.sinc(2*support*(t[:,None]-t))
    test = np.sinc(2*support*(new[:,None]-t))
    out = np.empty((len(h),len(new)), complex)
    patterns, which = np.unique(np.isfinite(h), axis=0, return_inverse=True)
    for i, valid in enumerate(patterns):
        rows = which == i
        gram = train[valid][:,valid]+ridge*np.eye(valid.sum())
        sol = solve(gram, h[rows][:,valid].T, assume_a="pos", check_finite=False)
        out[rows] = (test[:,valid]@sol).T
    return out


def complete(mode, a, f, h, P=.45, X=.36, ridge=.001):
    at, ft = ideal_axes(mode,a,f)
    pred = estimate(2*f/C,2*ft/C,h,P,ridge)
    if mode == 'ISAR':
        scale = 2*f[-1]/C
        pred = estimate(scale*np.radians(a),scale*np.radians(at),pred.T,X,ridge).T
    return at,ft,pred


def rows(mode,a,f,valid):
    # Each angle keeps its allotted share, regardless of its frequency step.
    w = np.zeros(valid.shape)
    for i, row in enumerate(valid):
        u = f[row]
        v = np.gradient(u)*hann(f)[row]
        w[i,row] = v/v.sum()
    if mode == 'ISAR':
        w *= (np.gradient(a)*hann(a))[:,None]
    return w


def alternative(method, mode, a, f, h, x, y):
    if method.startswith("LS"):
        kw = dict(P=(1.6 if mode=="range" else .7),X=.54) if method == "LS-wide" else {}
        a,f,h = complete(mode,a,f,h,**kw)
        w = taper(mode,a,f)
    else:
        valid = np.isfinite(h)
        if method == "rows":
            w = rows(mode,a,f,valid)
        else:
            w = taper(mode,a,f)*(valid if method=="equal" else density(mode,a,f,valid))
        h = np.nan_to_num(h)
    return fast(mode,a,f,h,x,y,w)


def withheld(mode,a,f,h):
    """Can measurements left out in each dimension be predicted? One deterministic split."""
    rng = np.random.default_rng(92)
    def score(t, v, support):
        hidden = np.isfinite(v) & (rng.random(v.shape) < .10)
        pred = estimate(t,t,np.where(hidden,np.nan,v),support,.001)
        error = np.sum(np.where(hidden,abs(pred-v)**2,0.),axis=1)
        total = np.sum(np.where(hidden,abs(v)**2,0.),axis=1)
        return np.sqrt(error.sum()/total.sum())

    error = score(2*f/C,h,.45)
    if mode == "ISAR":
        # Use the coarse band's common columns, not an angle seen at one frequency only.
        selector = np.where(np.mean(np.isfinite(h),axis=0)>.9)[0]
        error = max(error,score(2*f[-1]/C*np.radians(a),h[:,selector].T,.36))
    return error
