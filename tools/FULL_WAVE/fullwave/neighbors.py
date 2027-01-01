"""Directional size of a complex field change, per channel and frequency."""
import numpy as np
from .topology import check


def _along(x,a,radius,wrap,cancel):
    """Range maxima on an irregular cut. Cover each range by two dyadic windows."""
    check(cancel)
    x = np.asarray(x,dtype=float)
    if wrap:
        x = x%360.
    order = np.argsort(x)
    x = x[order]
    centers = np.concatenate([x-360.,x,x+360.]) if wrap else x
    lo = centers.searchsorted(x-radius,side='left')
    hi = centers.searchsorted(x+radius,side='right')
    # The azimuth radius is less than 180 degrees. No range needs
    # more than one copy of an index, even at a repeated 0/360.
    width = hi-lo
    largest = int(np.max(width))
    if largest<=1:
        return a
    work = a[order]
    out = np.empty_like(a)
    power = 1
    while power<=largest:
        check(cancel)
        rows = np.nonzero((width>=power)&(width<2*power))[0]
        if len(rows):
            out[order[rows]] = np.maximum(work[lo[rows]%len(x)],work[(hi[rows]-power)%len(x)])
        power *= 2
        if power<=largest:
            work = np.maximum(work,np.roll(work,-(power//2),axis=0))
    return out


def window(kR,monostatic):
    if not np.isfinite(kR) or kR<0.:
        raise ValueError("Expected a nonnegative electrical radius")
    return float(np.degrees(1./((2. if monostatic else 1.)*(1.+kR))))


def nearby(change,az,el,kR,monostatic=True,cancel=None,*,width=1.):
    """Largest change on either cut within a nominal radian of angular phase."""
    radius = min(width*window(kR,monostatic),np.nextafter(180.,0.))
    d = np.asarray(change,dtype=float)
    shaped = d.reshape(len(az),len(el),-1)
    a = _along(az,shaped,radius,True,cancel)
    b = _along(el,shaped.swapaxes(0,1),radius,False,cancel)
    return np.maximum(a,b.swapaxes(0,1)).reshape(d.shape)
