"""Pilot. Check images of interpolated currents formed before the FFT."""
from __future__ import annotations

from unittest.mock import patch

import numpy as np
from fullwave import illumination,volume


def guard(chi,conv,rank):
    """Scale-aware roundoff allowance for the projected residual."""
    # The padding, extraction and unitary Fourier transforms are
    # contractions in the Euclidean norm. A q by q symbol has norm
    # at most q times its largest absolute entry.
    op = conv.components*np.max(abs(conv.spectrum))
    if conv.mean_update is not None:
        op += len(chi)*np.linalg.norm(conv.mean_update)
    bound = 1.+3.*np.max(abs(chi))*op
    # Allow arithmetic on all three FFT axes, the material products,
    # pivot weighting and the direct residual. This multiplier is
    # empirical. The experiment measures it against every fresh FFT.
    cost = 16.+rank+np.log2(np.prod(conv.shape))
    return float(256*np.finfo(float).eps*cost*bound)


def attempt(mode,original,history):
    def run(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw):
        if 'direction_basis' not in info:
            return original(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw)
        assert tx is None and conductor is None
        last = None
        offer = None
        probe = illumination.first_product
        physical = conv.apply
        counts = history.setdefault('transfer',dict(rays=0,bad=0,applied=0,checked=0,
                                peak=0.,accepted_peak=0.,ratio=0.,extra=0,convolutions=0))

        def apply(x):
            nonlocal last
            y = physical(x)
            last = x,y
            return y

        class Mix(illumination.Directions):
            def __init__(self,*args):
                super().__init__(*args)
                self.images = np.empty_like(self.values)
                self.norms = np.zeros((2,self.rank))
                self.margin = guard(chi,conv,self.rank)
                self.seen = [0,0]
                counts['extra'] = max(counts['extra'],int(self.images.nbytes))
                counts['convolutions'] += 1

            def save(self,i,j,u):
                if i<self.rank:
                    super().save(i,j,u)
                    a,b = last
                    assert np.array_equal(a.ravel(),u)
                    self.images[j,i] = u-volume._apply(chi,b).ravel()
                    self.norms[j,i] = np.linalg.norm(u)

            def guess(self,i,j,norm):
                nonlocal offer
                u = super().guess(i,j,norm)
                if u is None:
                    return
                c = self.mix[:,i-self.rank]
                error = float(self.margin*(abs(c)@self.norms[j]))
                offer = self,c,error,j,u
                return u

        def test(a,seed,rhs,norm,tolerance):
            nonlocal offer
            if offer is None:
                return probe(a,seed,rhs,norm,tolerance)
            state,c,margin,j,u = offer
            assert seed is u
            offer = None
            image = c@state.images[j]
            counts['rays'] += 1
            scale = max(norm,1.e-100)
            bound = (float(np.linalg.norm(image-rhs))+margin)/scale
            eligible = bound<.95*tolerance
            if eligible:
                counts['applied'] += 1
            if mode=='images' and eligible and state.seen[j]%16:
                state.seen[j] += 1
                return None,bound
            current = a@u
            actual = float(np.linalg.norm(current-rhs)/scale)
            gap = float(np.linalg.norm(current-image))
            counts['checked'] += 1
            counts['ratio'] = max(counts['ratio'],gap/max(margin,1.e-100))
            counts['peak'] = max(counts['peak'],actual)
            if eligible:
                state.seen[j] += 1
                counts['accepted_peak'] = max(counts['accepted_peak'],actual)
                if actual>tolerance:
                    counts['bad'] += 1
            if actual<=tolerance:
                return None,actual
            return probe(a,seed,rhs,norm,tolerance)
        with patch.object(conv,'apply',apply),patch.object(illumination,'Directions',Mix), \
                patch.object(illumination,'first_product',test):
            return original(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw)
    return run
