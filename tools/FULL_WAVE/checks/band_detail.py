"""Attack the largest changes between two survey meshes in the frequency study."""
from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import sys
import numpy as np

from fullwave import solve
from fullwave.files import frame
from .baseline import load,REV
from .metrics import report,score
from .rocket_report import read
from .spectrum import physical


CASES = dict(survey=dict(quality='survey',minimum=110),standard=dict(),
             fine=dict(quality='fine'),edge=dict(quality='fine',minimum=7900,share=.015),
             screen=dict(quality='survey'),
             probes=dict(quality='survey',minimum=110,interior_points=64,power_check='lossless'),
             check=dict(quality='survey',minimum=110,verify=True))
SCALES = {'external':1.,'external55':.55,'external30':.30}


def cut():
    rows = read('results/spectrum_change.jsonl')
    direct, = [r for r in rows if r['method']=='direct']
    local, = [r for r in rows if r['method']=='native']
    freq = np.linspace(*direct['limits'],direct['nfreq'])
    freq = freq[np.random.default_rng(572).permutation(len(freq))]
    targets = [local['difference'][k] for k in ['worst','weak_worst']]
    return direct,freq,targets


def external(api,t,az,el,g,scale):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    shape = MeshShape(t)
    skin = api.skin_of(shape)
    h = api.Size.of(shape).side(g)*scale
    a = api.System(api.even(skin,h),g,threads=4)
    estimate = api._bytes(a.size,len(az))/2**30
    if estimate>11.:
        raise ValueError('Comparator exceeds the 11 GiB harness allowance')
    a.fill()
    a.factor()
    return a.fields(frame(az,np.full(len(az),el[0]))[0]),dict(dof=int(a.size),
                         estimate_GiB=float(estimate),side_m=h,scale=scale,revision=REV,alerts=[])


def compare(x,y,az,idx,channel):
    q = score(x[:,:2],y[:,:2])
    k = idx,channel
    delta = 20.*np.log10(np.maximum(abs(x[:,:2]),1.e-100)/np.maximum(abs(y[:,:2]),1.e-100))
    q.update(selected_dB=float(delta[k]),selected_error_m=float(abs(x[k]-y[k])),
        phase_deg=float(np.angle(x[k]*np.conjugate(y[k]),deg=True)),
        misses=[[float(az[i]),['VV','HH'][j],float(delta[i,j]),
                bool(abs(y[i,j])<abs(y[:,:2]).max()*.01)] for i,j in np.argwhere(abs(delta)>3.)])
    return q


def run(kind,n):
    source,freq,targets = cut()
    selected = targets[n]
    g = selected['ghz']
    t,az,el,extra = physical(source['name'],source['count'])
    i, = np.flatnonzero(az==selected['az'])
    j = ['VV','HH'].index(selected['channel'])
    assert selected['el']==el[0] and not extra
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    target = folder/f'band-detail-{kind}-{n}.npy'
    api = load() if kind.startswith('external') else None
    print(kind,g,file=sys.stderr,flush=True)
    args = dict(method=kind,selected=selected,save=str(target),ghz=g,trial=n)
    tic,cpu = perf_counter(),process_time()
    try:
        if kind=='shared':
            # Attribute the complete sweep time to the reference record once.
            k, = np.flatnonzero(freq==g)
            x = np.load(source['control'])[:,0,k]
            meta = dict(dof=source['dof'][0],alerts=[],source=source['control'])
        elif api is not None:
            x,meta = external(api,t,az,el,g,SCALES[kind])
        else:
            opts = dict(algorithm='dense',angular_interpolation=False,threads=4,**CASES[kind])
            result = solve(t,[g],az,el,options=opts)
            x = result.field[:,0,0]
            meta, = result.diagnostics
            args['options'] = opts
            if kind=='check':
                d = result.change_db[:,0,0]
                np.save(folder/f'band-change-{n}.npy',d)
                meta['selected_change_db'] = float(d[i,j])
    except ValueError as exc:
        return report('refused',tic,**args,reason=str(exc))
    seconds,ticks = perf_counter()-tic,process_time()-cpu
    np.save(target,x)
    y = np.load(folder/f'band-detail-fine-{n}.npy')
    data = compare(x,y,az,i,j)
    report('band_detail',tic,**args,wall_s=seconds,cpu_s=ticks,dof=meta['dof'],
        value=[float(x[i,j].real),float(x[i,j].imag)],details=meta,**data)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=[*CASES,*SCALES,'shared'])
    p.add_argument('n',type=int,choices=[0,1])
    run(**vars(p.parse_args()))
