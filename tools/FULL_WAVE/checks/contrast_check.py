"""Revisit large modeling errors after Krylov convergence with independent discretizations."""
from argparse import ArgumentParser
from time import perf_counter,process_time

from fullwave import solve
from .electrical_cells import result,report,pack
from .krylov_profile import PROBES,probe
from .tensor_cases import compare


def setup(name,method,quality):
    n,ka,eps,mu,tx = PROBES[name]
    job,ref = probe(name,n)
    settings = dict(threads=1,quality=quality,
                    power_check='passive' if complex(eps+mu).imag else 'lossless')
    medium = job['materials']['a']
    if method=='surface':
        medium['eps'] = eps
    elif method!='tensor':
        settings['volume_iteration'] = method
        settings['volume_extrapolate'] = quality!='survey'
    job['options'] = settings
    return job,ref


def run(name,method,quality,plan):
    job,ref = setup(name,method,quality)
    meta = dict(name=name,method=method,quality=quality,ghz=job['frequencies'][0],
                options=job['options'])
    start,cpu = perf_counter(),process_time()
    try:
        out = solve(**job,plan=plan)
    except ValueError as exc:
        report('contrast_refused',start,**meta,cpu_s=process_time()-cpu,reason=str(exc))
        return
    wall,ticks = perf_counter()-start,process_time()-cpu
    if plan:
        report('contrast_plan',start,**meta,cpu_s=ticks,plan=out)
        return
    x = out.field.reshape(-1,4)
    score = compare(x,ref,False)
    if method not in ('surface','tensor') and quality!='survey':
        a,b = (t.reshape(-1,4) for t in out.comparison())
        score = result(x,ref,a,b)
        meta.update(fine=pack(a),coarse=pack(b))
    report('contrast',start,**meta,score=score,detail=out.diagnostics[0],
           wall=wall,cpu_s=ticks,truth=pack(ref),values=pack(x))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=('contrast','large','paired'))
    p.add_argument('method',choices=('surface','compact','auto','gmres','tensor'))
    p.add_argument('--quality',choices=('survey','standard','fine'),default='standard')
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
