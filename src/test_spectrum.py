"""Adversarial unit checks of the standalone harmonic prototype, including fallback behavior."""
import unittest
from unittest.mock import patch
import numpy as np
from types import SimpleNamespace
from ghost_backend.twod.assembly import kernels as K
from scipy.special import jv
import spectrum as S
from score import scores,ABS

def mesh(n,degree,shift=(.02,-.013)):
    t=np.arange(n)*2*np.pi/n
    xy=np.array(shift)+np.stack([.12*np.cos(t)+.025*np.cos(2*t+.3),-.15*np.sin(t)],axis=1)
    parts=[]
    for j,(a,b) in enumerate(zip(xy,np.roll(xy,-1,axis=0))):
        ell=np.linalg.norm(b-a)
        ids=[j,(j+1)%n]+list(range(n+j*(degree-1),n+(j+1)*(degree-1)))
        parts.append(SimpleNamespace(center=.5*(a+b),p0=a,p1=b,normal=(b-a)[::-1]*[1,-1]/ell,length=ell,node_ids=ids))
    return SimpleNamespace(elements=parts,nodes=np.arange(n*degree))
class TestSpectrum(unittest.TestCase):
    def test_modes(self):
        for m in (7,23,57,123,257):
            for h in (0,-1,1,m//2,-(m//2)):
                a=np.array([np.exp((2j*np.pi*h/m)*np.arange(m))])
                x=np.linspace(-360,720,2051)
                np.testing.assert_allclose(S.synth(a,x)[0],np.exp(1j*h*np.deg2rad(x)),rtol=0,atol=7e-13)
    def test_majorant(self):
        for r in np.geomspace(.000001,64,151):
            m=S.width(r)
            if m is not None:
                first=m//2
                self.assertLess(4*np.sum(abs(jv(np.arange(first,300),r))),1.e-18)
        self.assertIsNone(S.width(65))
    def test_random(self):
        rng=np.random.default_rng(616)
        angles=np.r_[rng.uniform(-340,450,803),0.,360.,180.,1e-13]
        for d in (1,2,3):
            g=mesh(181,d)
            x=rng.normal(size=(181*d,5))+1j*rng.normal(size=(181*d,5))
            x[::8]*=1e-7
            x0=x.copy()
            for k in (.08,20.,138.,276.):
                plan=K.GridProjection(g,k,angles)
                for p,mask in [('SLP',None),('DLP',np.arange(181)%6!=0)]:
                    args=(g,x,k,angles,p,8,mask,'grid',plan)
                    y=K.farfield(*args);z=S.spectral(*args)
                    self.assertLess(np.max(abs(z-y)/np.max(abs(y),axis=1)[:,None]),5e-13)
                    np.testing.assert_array_equal(x,x0)
                    self.assertLessEqual(plan.bytes,plan.budget)
    def test_fallbacks(self):
        for n,shift,m,k,kind in [(128,0,40,8.,'grid'),(129,0,200,300.,'grid'),(256,0,500,22.,'matched'),
                (191,20.,500,21.,'grid'),(64,.15,500,2.,'grid')]:
            g=mesh(n,1,(shift,0))
            a=np.arange(m,dtype=float)%360
            plan=K.GridProjection(g,k,a)
            args=(g,np.ones(n),k,a,'DLP',8,None,kind,plan)
            with patch.object(S,'synth',side_effect=AssertionError):
                np.testing.assert_array_equal(S.spectral(*args),K.farfield(*args))
    def test_invalid(self):
        g=mesh(143,2);a=np.arange(360.)
        plan=K.GridProjection(g,4.,a)
        for x,p,az in [(np.ones(143),'SLP',a),(np.ones(286),'T',a),(np.ones(286),'SLP',a+1)]:
            with self.assertRaises(ValueError):S.spectral(g,x,4.,az,p,projection='grid',prepared_projection=plan)
    def test_interrupt(self):
        g=mesh(156,1);a=np.arange(360.);x=np.arange(156.)
        plan=K.GridProjection(g,4.,a)
        for error in (MemoryError,KeyboardInterrupt):
            with patch.object(S,'synth',side_effect=error):
                with self.assertRaises(error):S.spectral(g,x,4.,a,'SLP',projection='grid',prepared_projection=plan)
            np.testing.assert_array_equal(x,np.arange(156.))
    def test_nulls(self):
        a=np.array([[[1.,1.],[0.,1e-4],[1e-4,0.]]],complex)
        b=a.copy();b[0,1,0]=1j*(ABS*1.01);b[0,2,1]=-1j*(ABS*.99)
        b[0,1,1]*=np.exp(1j*np.deg2rad(1.01e-5))
        stat=scores(b,a)
        self.assertEqual((stat['dark'],stat['floor_miss'],stat['phase_miss']),(2,1,1))
        with self.assertRaises(ValueError): scores(b,a*0.)
        with self.assertRaises(ValueError): scores(b+np.nan,a)
if __name__=='__main__':unittest.main()
