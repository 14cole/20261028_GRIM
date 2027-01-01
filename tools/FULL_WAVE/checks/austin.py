"""Held-out UT Austin benchmark data. No field normalization, clipping or curve fitting.

Dimensions from the problem statements at checks.austin_download.REV. The
NASA target is the analytic Woo et al. almond (IEEE Antennas and Propagation
Magazine 35(1), 84-89, 1993). Semi-axes cross-checked with CompScienceMeshes.jl
e892253fbce6721da8c9a95ac0b8bb488b137f08 and bempp-cl
a1eaaef9f96b9dd3d7c56b076740e06852a6e1c0. No mesh or source code imported.
"""
import argparse
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np

from fullwave import solve
from orchestration.checks.full_wave.bodies import box
from .austin_download import REV, fetch
from .metrics import report,score


def tables(name, band, source='both'):
    """Yield separate frequency groups, on the original half-degree samples."""
    almond = name.startswith('III')
    slot = f's1.fx{band+1}' if almond else 'sx1.'+['f9','f10','fx1','f11'][band]
    if name.startswith('IV'):
        slot = 's1.'+['fx1','f10','fx2','f11' if name=='IVC' else 'fx3'][band]
    tag = f"_rcs.{name[:-1]}.{name[-1]}.{slot}."
    by_freq = {}
    fetch('LICENSE.txt',offline=True)
    with ZipFile(fetch(name+'.zip',offline=True)) as archive:
        for p in archive.namelist():
            if tag+'V.txt' not in p:
                continue
            kind = Path(p).name.split('_')[0]
            # Exclude the larger measurement target, whose effective size
            # and file frequency differ from the named small almond.
            # For the PRIME data the authors have already tabulated
            # measurements on scaled PEC models at size s1 frequencies.
            if ((not name.startswith('IV') and kind in ('meas.m2','meas.m3')) or
                    (source!='both' and not kind.startswith(source))):
                continue
            v, h = [np.loadtxt(archive.open(p[:-5]+ch+'.txt')) for ch in 'VH']
            if not np.array_equal(v[:,:3],h[:,:3]) or not np.isfinite([v,h]).all():
                raise ValueError(f"Malformed reference {p}")
            freq = np.unique(v[:,0]).item()*1.e-9
            keep = np.isclose(2*v[:,2],np.rint(2*v[:,2]),rtol=0.,atol=1.e-8)
            az = v[keep,2]
            if not (np.all(v[:,1]==90) and az[0]==0 and np.all(np.diff(az)==.5)):
                raise ValueError(f"Unexpected angles in {p}")
            data = np.column_stack([v[keep,3],h[keep,3]])
            refs = by_freq.setdefault(freq,(az,{}))
            if not np.array_equal(refs[0],az):
                raise ValueError("Different azimuth sampling")
            refs[1][kind] = data
    if not by_freq:
        raise ValueError("No such calibrated data for this problem and source")
    return by_freq


def plate(name,band):
    width = .0254*6
    def layer(start,thickness):
        a = width*np.array([7/8,1/2])
        return box([start,*-a],[start+thickness,*a])
    metal = layer(-.064*.0254,.064*.0254)
    if name=='IIA':
        return metal[[1,7]],dict(blocks={'*':dict(sheet=0.)})
    if name=='IIB':
        return metal,{}
    resin = dict(eps=[2.61,-[.0360,.0354,.0346,.0321][band]])
    mag = dict(eps=[[17.,16.9,16.9,16.9][band],-[.353,.393,.347,.337][band]],
               mu=[[3.33,2.46,1.99,1.45][band],-[1.72,1.95,1.92,1.73][band]])
    if name in ('IIC','IID'):
        return layer(0.,.0015), dict(blocks={'*':dict(minus='slab',plus='air')},
                                     materials={'slab':resin if name=='IIC' else mag})
    if name not in ('IIE','IIF'):
        raise ValueError("Unknown Austin plate")
    # Explicit unlike solids sharing a plane, absorber on the +x face.
    a = metal if name=='IIE' else layer(-.0015,.0015)
    b = layer(0.,.0015)
    media = {'mag':mag}
    if name=='IIF':
        media['resin'] = resin
    sides = {'rear':dict(minus='pec' if name=='IIE' else 'resin',plus='air'),
             'front':dict(minus='mag',plus='air')}
    return (np.concatenate([a,b]),np.repeat([0,1],12),tuple(sides)),dict(blocks=sides,materials=media)


def almond_surface(samples=80):
    """Piecewise ellipsoid and elliptical ogive. Return tail, nose and joint separately."""
    length = .0254*9.936
    psi = 2*np.pi*np.arange(samples)/samples
    cross = np.column_stack([np.zeros_like(psi),29/150*np.cos(psi),29/450*np.sin(psi)])
    s = np.linspace(-np.pi/2,0,samples//2+1)
    u = np.linspace(0,1,samples//2+1)[1:]
    x = np.r_[5/12*np.sin(s),7/12*u]
    fraction = np.r_[np.cos(s),25*(np.sqrt(1-(.28*u)**2)-.96)]
    fraction[[0,-1]] = 0
    rings = length*(fraction[:,None,None]*cross[None]+x[:,None,None]*[1,0,0])
    aft, fore = rings[:-1],rings[1:]
    af = np.stack([aft,np.roll(aft,-1,axis=1),fore],axis=2)
    ff = np.stack([fore,np.roll(aft,-1,axis=1),np.roll(fore,-1,axis=1)],axis=2)
    i = samples//2
    tail = np.concatenate([af[1:i],ff[:i]]).reshape(-1,3,3)
    nose = np.concatenate([af[i:],ff[i:-1]]).reshape(-1,3,3)
    rim = rings[i]
    joint = np.stack([np.zeros_like(rim),rim,np.roll(rim,-1,axis=0)],axis=1)
    return tail,nose,joint


def almond(name,band):
    tail,nose,joint = almond_surface()
    resin = dict(eps=[[2.96,2.91,2.90,2.88][band],-[.0963,.0860,.0822,.0785][band]])
    materials = dict(resin=resin)
    if name=='IIIA':
        return np.concatenate([tail,nose]),{}
    if name=='IIIB':
        return np.concatenate([tail,nose]),dict(materials=materials,blocks={'*':dict(minus='resin',plus='air')})
    if name=='IIIC':
        labels = np.repeat([0,1,2],[len(tail),len(nose),len(joint)])
        sides = dict(tail=dict(minus='pec',plus='air'),nose=dict(minus='resin',plus='air'),
                     wall=dict(minus='pec',plus='resin'))
        return (np.concatenate([tail,nose,joint]),labels,tuple(sides)),dict(materials=materials,blocks=sides)
    if name=='IIID':
        labels = np.repeat([0,1],[len(tail),len(nose)])
        sides = dict(tail=dict(minus='resin',plus='air',sheet=0.),nose=dict(minus='resin',plus='air'))
        return (np.concatenate([tail,nose]),labels,tuple(sides)),dict(materials=materials,blocks=sides)
    raise ValueError("Unknown Austin almond")


def compare(value,az,db):
    amplitude = 10.**(db/20)/np.sqrt(4*np.pi)
    data = score(np.abs(value),amplitude)
    data['relative_magnitude_peak'] = data.pop('relative_complex_peak')
    i,j = divmod(data['index'],2)
    delta = 20*np.log10(np.maximum(abs(value),amplitude.max()*1.e-15)/amplitude)
    weak = db<db.max()-40.
    iw,jw = np.unravel_index(np.where(weak,abs(delta),-1.).argmax(),delta.shape)
    data.update(worst_az=float(az[i]),channel=('VV','HH')[j],
                weak_az=float(az[iw]) if weak.any() else None,
                weak_channel=('VV','HH')[jw] if weak.any() else None,
                over_1dB=int(((abs(delta)>1)&~weak).sum()),
                over_3dB_samples=[[float(az[i]),('VV','HH')[j],round(float(delta[i,j]),5),bool(weak[i,j])]
                                  for i,j in zip(*np.nonzero(abs(delta)>3))])
    return data


def trial(name,band,source,plan,options):
    for freq,(az,refs) in tables(name,band,source).items():
        args = dict(name=name,band=band,revision=REV,ghz=freq,options=options)
        start = perf_counter()
        try:
            obj,model = (almond if name.startswith('III') else plate)(name,band)
            out = solve(obj,[freq],az,options=options,plan=plan,**model)
        except ValueError as reason:
            report('refused',start,**args,reason=str(reason))
            continue
        if plan:
            report('plan',start,**args,details=out[0])
        else:
            checks = {typ:compare(out.field[:,0,0,:2],az,db) for typ,db in refs.items()}
            report('Austin',start,**args,details=out.diagnostics[0],scores=checks)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',choices=['II'+c for c in 'ABCDEF']+['III'+c for c in 'ABCD'])
    p.add_argument('--band',type=int,choices=range(4),default=0)
    p.add_argument('--source',choices=('ref','meas','both'),default='both')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--historical',action='store_true',help='Replay the earlier processor-dependent mesh ordering')
    p.add_argument('--options',type=json.loads,default={})
    a = p.parse_args()
    from .mesh_trace import order
    with order(not a.historical):
        trial(a.name,a.band,a.source,a.plan,a.options)
