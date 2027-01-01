"""Out-of-family tests of the fixed translation thresholds, without recalibration."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from . import prime,coated_suite
from .baseline import fixture
from .matched_report import restore as matched
from .large_pec import load
from .metrics import report
from .traction import collect,restore


LIST = {'IVA':(1,2,3),'IVB':(1,),'IVC':(1,2),'rocket':(1.5,3.,4.),'loaded':(1.5,)}


def problem(case,number):
    if case.startswith('IV'):
        index = int(number)
        ((f,(az,refs)),) = prime.tables(case,index).items()
        t = prime.surface(case,'AA')
        prime.alignment(t)
        data = prime.model(case,index)
        media = [(complex(*data['materials']['resin']['eps']),1.)] if data else None
        ref = dict(published=10.**(refs['ref']/20.)/np.sqrt(4.*np.pi))
        return t*[-1.,-1.,1.],f,az,data,media,ref
    f = number
    t,az,_,_ = fixture('rocket',f)
    if case=='rocket':
        ref = dict(original=matched()[f,'reference'][:,:2],tight=load(f'tight-{f:g}','current_fields.csv')[:,:2])
        data = {}
    else:
        ref = {k:load(k,'loaded_fields.csv')[:,:2] for k in ('fine','highRim')}
        data = coated_suite.model('loaded')
    return t,f,az,data,None,ref


def run(case,number,plan):
    assert number in LIST[case]
    mesh,ghz,az,model,media,refs = problem(case,number)
    opt = dict(threads=4,angular_interpolation=False,verify=case.startswith('IV'))
    label = f'{case}-{number:g}'
    meta = dict(label=label,body=case,number=number,options=opt,ghz=ghz)
    values,stats = [],[]
    start,work = perf_counter(),process_time()
    with collect(media,values,stats):
        try:
            out = solve(mesh,[ghz],az,**model,options=opt,plan=plan)
        except ValueError as exc:
            return report('refused',start,**meta,reason=str(exc))
    if plan:
        return report('plan',start,**meta,details=out)
    stages = [x[:,0,0] for x in out.comparison()[::-1]] if opt['verify'] else [out.field[:,0,0]]
    grids = ('coarse','fine') if opt['verify'] else ('direct',)
    archive = dict(az=az)
    errors = {}
    for tag,v,x in zip(grids,values,stages,strict=True):
        restore(v,az,np.zeros_like(az),ghz,out.diagnostics[0])
        np.testing.assert_allclose(v['field'],x,atol=1.e-10*abs(x).max(),rtol=0.)
        archive.update({tag+'_'+k:w for k,w in v.items()})
        errors[tag] = {}
        for name,ref in refs.items():
            assert ref.shape==(len(az),2)
            db = 20.*np.log10(np.maximum(abs(x[:,:2]),1.e-100)/np.maximum(abs(ref),1.e-100))
            band = abs(ref)>=.01*abs(ref).max()
            errors[tag][name] = [float(abs(db[b]).max(initial=0.)) for b in [band,~band]]
    np.savez(Path('scratch')/f'traction-{label}.npz',**archive)
    report('trial',start,**meta,cpu_s=process_time()-work,details=out.diagnostics[0],
           stats=stats,grids=grids,error=errors)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('case',choices=LIST)
    p.add_argument('number',type=float)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
