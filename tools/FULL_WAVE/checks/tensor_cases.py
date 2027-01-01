"""End-to-end variable material tests using an independently solvable family."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import numpy as np
from fullwave import solve
from orchestration.checks.full_wave.bodies import ball_mesh
from .tensor_reference import PROFILES,SHIFTS,material,fields,R,CENTER,C0
from .metrics import report,score


CHANNELS = ('VV','HH','VH','HV')


def directions(mono):
    if mono:
        return np.array([11.,86.,144.,197.]),np.array([11.]),None
    return 23.+15*np.arange(-12,12),np.array([-61.,-26.,-17.,0.,17.,38.,65.]),(23.,17.)


def target(name,ghz,mono,**kw):
    az,el,tx = directions(mono)
    a,e = np.repeat(az,len(el)),np.tile(el,len(az))
    x = fields(name,ghz,a,e,tx,**kw)
    if name=='air':
        x[:] = 0.
    return x


def compare(x,y,mono):
    peak = float(abs(y).max())
    if peak==0.:
        return dict(zeros=y.size,max_leakage_m=float(abs(x).max()))
    finite = abs(y)>peak*1.e-12
    result = score(x[finite],y[finite])
    result['peak_m'] = peak
    result['zeros'] = int((~finite).sum())
    result['max_leakage_m'] = float(abs(x[~finite]).max(initial=0.))
    result['all_complex_peak'] = float(abs(x-y).max()/peak)
    az,el,_ = directions(mono)
    delta = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
    result['misses'] = [dict(az=float(az[i//len(el)]),el=float(el[i%len(el)]),channel=CHANNELS[j],
                            weak=bool(abs(y[i,j])<peak*.01),dB=float(delta[i,j]),
                            delta_m=float(abs(x[i,j]-y[i,j])))
                        for i,j in np.argwhere(finite & (abs(delta)>1.))]
    return result


def config(method,threads):
    kw = dict(threads=threads)
    if method in ('standard','fine','survey'):
        return dict(kw,quality=method)
    return dict(kw,volume_cells=int(method))


def run(name,kind,ka,methods,mono,threads,subdivision,tag,retain=False):
    ghz = ka*C0/(2*np.pi*R*1.e9)
    az,el,tx = directions(mono)
    settings = dict(name=name,mapping=kind,tag=tag,ka=ka,ghz=ghz,mono=mono,subdivision=subdivision)
    start = perf_counter()
    reference = target(name,ghz,mono,degree=22,tolerance=1.e-12)
    trial = target(name,ghz,mono,degree=14,tolerance=1.e-9,analytic=name in ('constant','air'))
    diff = float(abs(trial-reference).max())
    record = dict(reference_change_m=diff,reference_seconds=perf_counter()-start)
    profile = PROFILES[name]
    mesh = ball_mesh(R,subdivision)+CENTER
    model = dict(blocks={'*':dict(minus='body',plus='air')},
                 materials={'body':dict(eps=material(profile.eps,kind),mu=material(profile.mu,kind))})
    for method in methods:
        opt = config(method,threads)
        save = Path('scratch')/f'tensor-{tag}-{name}-{kind}-{ka:g}-{mono}-{method}.npz'
        begin,cpu = perf_counter(),process_time()
        try:
            out = solve(mesh,[ghz],az,el,transmitter=tx,options=opt,progress=None,**model)
        except ValueError as exc:
            report('refused',begin,**settings,**record,reason=str(exc),options=opt,method=method)
            continue
        duration,ticks = perf_counter()-begin,process_time()-cpu
        x = out.field[:,:,0].reshape(-1,4)
        result = compare(x,reference,mono)
        if retain:
            result.update(test=np.ascontiguousarray(x).view(float).tolist(),
                          truth=np.ascontiguousarray(reference).view(float).tolist())
        np.savez(save,test=x,reference=reference,az=az,el=el)
        report('tensor',begin,**settings,**record,method=method,options=opt,details=out.diagnostics[0],
               path=str(save),wall_s=duration,cpu_s=ticks,**result)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=PROFILES)
    p.add_argument('kind',choices=SHIFTS)
    p.add_argument('--ka',type=float,default=1.32)
    p.add_argument('--methods',nargs='+',default=['10','16','standard'])
    p.add_argument('--mono',action='store_true')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--subdivision',type=int,default=4)
    p.add_argument('--tag',default='series')
    p.add_argument('--retain',action='store_true')
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
