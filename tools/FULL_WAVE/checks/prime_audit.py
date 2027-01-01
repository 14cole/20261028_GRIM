"""Audit the existing verification policy on PRIME without adjusting any settings."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from fullwave.review import read as read_grid
from fullwave.refinement import compare_samples,MAIN,WEAK
from .austin import tables,compare
from .austin_download import REV
from .metrics import report
from .prime import surface,alignment,model


def flags(fine,coarse):
    """Compute the local two-grid indicators without using the external control."""
    s = compare_samples(fine,coarse)
    # Identical rules to refinement.compare including the -80 dB floor
    # used to avoid a roundoff warning near exact symmetry zeros.
    active = s.stronger>=s.peak*1.e-4
    magnitude = active & (abs(s.db)>np.where(s.main,1.,3.))
    coherent = active & (s.relative>np.where(s.main,MAIN,WEAK))
    flagged = magnitude | coherent
    return magnitude[:,:2],flagged[:,:2],s


def samples(fine,coarse,ref):
    """Score co-polar magnitudes on the published floor using the runtime flag."""
    visible = ref>=ref.max()-40.
    both = []
    for f in (coarse,fine):
        delta = 20.*np.log10(np.maximum(abs(f[:,:2])*np.sqrt(4.*np.pi),1.e-100))-ref
        both.append(delta)
    return *both,visible,*flags(fine,coarse)


def audit(fine,coarse,ref):
    x,y,main,magnitude,alert,s = samples(fine,coarse,ref)
    def score(e,mask):
        missed = (abs(e)>3.)&mask
        quiet = mask & ~alert
        return dict(count=int(mask.sum()),flags=int((mask&alert).sum()),
                    off=int(missed.sum()),detected=int((missed&alert).sum()),
                    magnitude=int((missed&magnitude).sum()),
                    worst_quiet=float(abs(e[quiet]).max(initial=0.)),
                    within_one=int((mask & (abs(e)<=1.)).sum()))
    return dict(coarse=score(x,main),fine=score(y,main),
                weak_coarse=score(x,~main),weak_fine=score(y,~main),
                peak_change_m=float(abs(s.delta).max()))


PAGING = dict(algorithm="symmetric",scratch_dir="scratch",scratch_gb=26.5,pack_scratch=True)


def run(name,band,mesh,plan,paged=False):
    ((ghz,(az,ref)),) = tables(name,band).items()
    if paged and name!='IVB':
        raise ValueError("The reciprocal trial is for the resin body")
    options = dict(verify=True,**(PAGING if paged else {}))
    args = dict(name=name,mesh=mesh,band=band,ghz=ghz,revision=REV,options=options)
    tic = perf_counter()
    t = surface(name,mesh)
    alignment(t)
    t *= [-1.,-1.,1.]
    try:
        out = solve(t,[ghz],az,**model(name,band),options=options,plan=plan)
    except ValueError as exc:
        return report('refused',tic,**args,reason=str(exc))
    if plan:
        return report('plan',tic,**args,details=out)
    elapsed = perf_counter()-tic
    suffix = '-paged' if paged else ''
    save = Path('scratch')/f'prime-check-{name}-{mesh}-{band}{suffix}.grim'
    out.save(save)
    grid = read_grid(save,refined=True)
    fine,coarse = [x[:,0,0] for x in out.comparison()]
    np.testing.assert_array_equal(grid.field[:,0,0],fine)
    np.testing.assert_array_equal((grid.field-grid.delta)[:,0,0],coarse)
    ac = audit(fine,coarse,ref['ref'])
    scores = {label:{k:compare(x[:,:2],az,y) for k,y in ref.items()}
              for label,x in [('coarse',coarse),('fine',fine)]}
    for label in ('coarse','fine'):
        assert ac[label]['off']==scores[label]['ref']['over_3dB']
        assert ac['weak_'+label]['off']==scores[label]['ref']['weak_over_3dB']
    report('verified_grid',tic,**args,elapsed=elapsed,save=str(save),details=out.diagnostics[0],
           check=ac,scores=scores)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['IVA','IVB','IVC'])
    p.add_argument('band',type=int,choices=range(4))
    p.add_argument('--mesh',choices=['AA','AB'],default='AA')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--paged',action='store_true')
    run(**vars(p.parse_args()))
