"""Independent exact cylindrical harmonic solution for a six-layer magnetodielectric.

At each radius propagate the physical trace and the scaled normal derivative
(d/dr)/(k0 epsilon) for VV or (d/dr)/(k0 mu) for HH. The outer trace fixes
the outgoing Hankel coefficient in the air exterior. Geometry constants and
angle conventions are shared with the test fixture; no GHOST code is imported.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.special import jv, yv, jvp, yvp, hankel2, h2vp
from heldout import RADII, MEDIA, CENTER, FREQS

def coefficient(order, freq, pol):
    k0=2*np.pi*freq*1e9/299792458.
    eps=np.asarray([complex(x[0],x[1]) for x in MEDIA])
    mu=np.asarray([complex(x[2],x[3]) for x in MEDIA])
    index=np.sqrt(eps*mu)
    trace_scale=index/(eps if pol=='VV' else mu)
    x=index[0]*k0*RADII[0]
    state=np.array([jv(order,x),trace_scale[0]*jvp(order,x)])
    for i in range(1,len(RADII)):
        state/=np.max(abs(state))
        inner=index[i]*k0*RADII[i-1]
        outer=index[i]*k0*RADII[i]
        jinner,yinner=jv(order,inner),yv(order,inner)
        inner_basis=[[1,1],[trace_scale[i]*jvp(order,inner)/jinner, trace_scale[i]*yvp(order,inner)/yinner]]
        outer_basis=[[jv(order,outer)/jinner,yv(order,outer)/yinner],
                     [trace_scale[i]*jvp(order,outer)/jinner,trace_scale[i]*yvp(order,outer)/yinner]]
        state=np.asarray(outer_basis) @ np.linalg.solve(inner_basis,state)
    u,du=state
    x=k0*RADII[-1]
    return (du*jv(order,x)-u*jvp(order,x))/(u*h2vp(order,x)-du*hankel2(order,x))

def field(freq,pol,inc,obs,count):
    ki=2*np.pi*freq*1.e9/299792458.
    inc=np.deg2rad(inc)[:,None]
    obs=np.deg2rad(obs)[None,:]
    phase=ki*(CENTER[0]*(np.cos(inc)+np.cos(obs))+CENTER[1]*(np.sin(inc)+np.sin(obs)))
    # Incoming direction is specified from the source toward the origin; the
    # reported observation azimuth is the outward direction.
    series=np.full_like(phase,coefficient(0,freq,pol),dtype=complex)
    for m in range(1,count):
        series+=2*((-1)**m)*coefficient(m,freq,pol)*np.cos(m*(obs-inc))
    return -4j*np.exp(1j*phase)*series

def main(root):
    a=np.load(root/'radial_dense.npz')
    b=np.load(root/'radial_near.npz')
    inc,obs=a['incidence'],a['observation']
    results={}
    archive=dict(frequencies=FREQS,incidence=inc,observation=obs)
    for p in ('VV','HH'):
        refs=np.stack([field(f,p,inc,obs,32) for f in FREQS])
        archive[p]=refs
        base=np.max(abs(refs),axis=(1,2))
        small=np.stack([field(f,p,inc,obs,20) for f in FREQS])
        delta=lambda x:list(np.max(abs(x-refs),axis=(1,2))/base)
        results[p]={'dense':delta(a[p]),'compressed':delta(b[p]),'series_20_vs_32':delta(small)}
        same=(np.max(abs(b[p]-a[p]),axis=(1,2))/np.max(abs(a[p]),axis=(1,2)))
        results[p]['compressed_minus_dense_over_dense_peak']=list(same)
    np.savez(root/'radial_series.npz',**archive)
    doc=json.dumps(results,indent=2)+'\n'
    (root/'radial_analytic.json').write_text(doc)
    print(doc)
    assert max(max(r['dense']+r['compressed']) for r in results.values()) < 2.e-4
    assert max(max(r['series_20_vs_32']) for r in results.values()) < 1.e-11
    assert max(max(r['compressed_minus_dense_over_dense_peak']) for r in results.values()) < 1.e-8
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('results',type=Path)
    main(parser.parse_args().results)
