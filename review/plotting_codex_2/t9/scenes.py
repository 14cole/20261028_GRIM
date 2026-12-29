import numpy as np
from methods import phase

POINT = [(.127,.172,1.)]
EDGE = [(.395,.392,1.)]
PAIR = [(0.,0.,1.), (.163,.214,.1*np.exp(1.3j))]


def scene(mode, label="missing", seed=0, points=POINT, noise=0.):
    rng = np.random.default_rng(seed)
    a = np.linspace(-12,12,121 if mode=="ISAR" else 33)
    f = np.linspace(8e9,12e9,121)
    if label != "uniform":
        if mode == "ISAR":
            a = np.r_[np.linspace(-12,0,101),np.linspace(.6,12,20)]
            if label == "axes":
                f = np.r_[np.linspace(8e9,10e9,101),np.linspace(10.1e9,12e9,20)]
        else:
            f[1:-1] += np.diff(f)[0]*rng.uniform(-.1,.1,len(f)-2)
    h = phase(a,f,points)
    if mode == "ISAR" and label not in ("axes", "uniform"):
        h[101:, np.arange(len(f))%4 != 0] = np.nan
    if noise:
        h += noise*(rng.normal(size=h.shape)+1j*rng.normal(size=h.shape))/np.sqrt(2)
    if label in ("missing","axes"):
        h[rng.random(h.shape) < .03] = np.nan
    if label == "hole":
        h[:,56:65] = np.nan
    return a,f,h
