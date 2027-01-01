"""Compare tighter solves on pivot directions and the cost of the terminal FFT."""
from argparse import ArgumentParser
from unittest.mock import patch

import numpy as np

from fullwave import volume,illumination
from .moment_cuts import CASES, run


MODES = ('tighten','terminal','joint','adaptive')


def trial(mode,original,history):
    def fields(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw):
        assert tx is None and conductor is None
        stats = history.setdefault('pivots',dict(calls=0,tight=0,repeated=0,unchanged=0,extra=0))
        factor,active,compare = 1.,False,False
        last = None
        apply = conv.apply
        iterate = volume.gmres
        selected = history.setdefault('adaptive_grids',[])
        key = [list(conv.grid),float(d),int(chi.shape[1])]
        tighten = mode in ('tighten','joint') or mode=='adaptive' and key in selected

        class Test(illumination.Directions):
            def guess(self,i,*args):
                nonlocal factor
                if tighten and i<self.rank:
                    factor = 1./max(2.,2.*self.stats['gain'])
                else:
                    factor = 1.
                return super().guess(i,*args)

            def test(self,i,j,a,seed,rhs,norm,tol):
                return super().test(i,j,a,seed,rhs,norm,tol*factor)

        def gmres(a,b,**opts):
            nonlocal active,compare,last
            last = None
            compare = False
            active = mode in ('terminal','joint','adaptive')
            stats['calls'] += 1
            if factor<1.:
                opts[volume._GMRES_RELATIVE] *= factor
                stats['tight'] += 1
            result = iterate(a,b,**opts)
            compare,active = active and last is not None,False
            return result

        def product(u):
            nonlocal last,compare
            if compare:
                before,response = last
                last = None
                compare = False
                stats['repeated'] += 1
                if np.array_equal(u,before):
                    stats['unchanged'] += 1
                    return response
            if active:
                last = None
            v = apply(u)
            if active:
                last = u.copy(),v.copy()
                stats['extra'] = max(stats['extra'],u.nbytes+v.nbytes)
            return v

        with patch.object(volume,'gmres',gmres),patch.object(conv,'apply',product), \
                patch.object(illumination,'Directions',Test):
            result = original(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw)
        if mode=='adaptive' and not tighten and 'volume_prediction' in info:
            batches = info.get('direction_basis',{}).get('batches',[])
            trials = sum(b['rank'] for b in batches)
            if trials and sum(b['solves'] for b in batches)>=trials:
                selected.append(key)
        return result
    return fields


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=MODES)
    run(**vars(p.parse_args()),trial=trial)
