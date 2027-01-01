"""Probe small returns next to large ones when both solves share a geometry error."""
import numpy as np

from fullwave.neighbors import window,_along
from fullwave.refinement import compare_samples,angular_change,WEAK
from .uncertainty_report import prime,rocket,blind
from .reliability_report import RUNS
from .rocket_report import read


def meridians():
    for r in read(RUNS):
        if r['case']=='checked':
            x,y,z = (np.array(r[k],float).view(complex) for k in ('fine','coarse','control'))
            comp = compare_samples(x[:,:2],z,reference=True)
            yield ('Meridians '+r['profile'],r['name'],x,y,[0.],r['elevation'],r['kR'],r,
                   comp.db,comp.main,None)


def shapes(paged,assembly,oblique):
    yield from meridians()
    yield from prime(paged)
    if assembly:
        yield from rocket()
    if oblique:
        yield from blind()


def neighborhood(a,axes,radius):
    radius = min(radius,np.nextafter(180.,0.))
    az,el = axes
    table = a.reshape(len(az),len(el),-1)
    v = _along(az,table,radius,True,None)
    w = _along(el,table.swapaxes(0,1),radius,False,None)
    return np.maximum(v,w.swapaxes(0,1)).reshape(a.shape)


def angle(row):
    d = row['details']
    # First-order free-space phase change over incoming and outgoing paths.
    # Ring curvature reports the two-way phase change directly.
    return max(2.*d.get('geometry_change',{}).get('max_rad',0.),
               d.get('rings',{}).get('mesh_phase_rad',0.))


def indicators(f,c,axes,kR,r):
    mono = r.get('tx') is None
    s = compare_samples(f,c)
    point,extra,_ = angular_change(s,f,axes,kR,mono)
    base = point|extra
    radius = window(kR,mono)
    mag = abs(f)
    visible = s.stronger>=s.peak*1.e-4
    factor = min(1.,angle(r))
    one = neighborhood(mag,axes,radius)
    half = neighborhood(mag,axes,np.pi*radius)
    delta = neighborhood(abs(s.delta),axes,np.pi*radius)
    candidates = dict(angular=np.zeros_like(mag),wider=delta,radian=factor*one,
                      half=factor*half,swing=factor*(half-mag),cut=factor*mag.max(axis=0))
    for name,proxy in candidates.items():
        yield name,base|(visible&(proxy>WEAK*mag))


def single(f,axes,kR,row):
    """Other geometric sensitivity estimates that use a single calculated field."""
    mono = row.get('tx') is None
    radius = np.pi*window(kR,mono)
    mag = abs(f)
    factor = min(1.,angle(row))
    level = WEAK*mag
    active = mag>=mag.max()*1.e-4
    half = neighborhood(mag,axes,radius)
    full = neighborhood(mag,axes,2.*radius)
    rms = np.sqrt(np.mean(mag**2,axis=0))
    candidates = dict(no_check=0.,half=factor*half,swing=factor*(half-mag),period=factor*full,
                      change=factor*(full-mag),rms=factor*rms,
                      both=factor*np.maximum(half-mag,rms),cut=factor*mag.max(axis=0))
    for method,proxy in candidates.items():
        yield method,active&(proxy>level)
