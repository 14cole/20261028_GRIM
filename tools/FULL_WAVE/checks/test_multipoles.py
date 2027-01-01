"""Check the separated-sphere reference independently of triangle currents."""
import unittest
import numpy as np
from orchestration.checks.full_wave.bodies import ball_field,looks_of,C0,odd_meshes
from .multipoles import Ball,fields,quadrature,vectors,ETA
from .sweeps import surface
from .equations import transmission
from .odd import CLEAN
from fullwave.topology import prepare_pec,signed_volume


class Multipoles(unittest.TestCase):
    def test_orthonormal(self):
        n,w = quadrature(8)
        _,x,s = vectors(n,5)
        trace = np.concatenate([x,s],axis=2)*np.sqrt(w)[:,None,None]
        a = trace.reshape(len(n)*3,-1)
        np.testing.assert_allclose(a.conj().T@a,np.eye(a.shape[1]),atol=1.e-13)

    def test_single(self):
        g = .75
        u = .1*2.e9*np.pi*g/C0
        z = 33.-75j
        ep,mu = 2.5-.3j,1.2-.1j
        az,el = np.array([0.,35.,90.,50.,78.]),np.array([-90.,18.,20.,85.,90.])
        center = (.02,.3,-.08)
        shift = np.exp(2j*(u/.1)*(looks_of(az,el)[0]@center))
        for ball,ref in [(Ball(center,.1),ball_field(.1,g)),
                         (Ball(center,.1,impedance=z),.1*surface(np.array([u]),z/ETA)[0]),
                         (Ball(center,.1,(ep,mu)),.1*transmission(np.array([u]),ep,mu,'exact')[0][0])]:
            result = fields([ball],g,az,el,degree=9)
            self.assertLess(float(abs(result[:,:2]-ref*shift[:,None]).max()),1.e-12)
            self.assertLess(float(abs(result[:,2:]).max()),1.e-12)

    def test_bistatic(self):
        from .tensor_reference import fields as mie,PROFILES
        profile = PROFILES['constant']
        g,r = 1.1,.058
        center = (.023,-.06,.085)
        polar = np.array([9.,153.,70.,343.]),np.array([17.,-5.,-43.,70.])
        tx = (13.,48.)
        for pec in (False,True):
            data = None if pec else (profile.eps[0],profile.mu[0])
            a = fields([Ball(center,r,data)],g,*polar,degree=10,tx=tx)
            b = mie('constant',g,*polar,tx,radius=r,center=np.array(center),analytic=True,metal=pec)
            np.testing.assert_allclose(a,b,atol=1.e-13,rtol=1.e-12)
        others = [Ball(center,.013,impedance=12.-9.j),Ball((-.03,.02,.04),.027)]
        az,el = polar[0][:1],polar[1][:1]
        a, = fields(others,g,az,el,degree=6,tx=tx)
        b, = fields(others,g,[tx[0]],[tx[1]],degree=6,tx=(az[0],el[0]))
        np.testing.assert_allclose(a,b[[0,1,3,2]],atol=1.e-12)

    def test_pair(self):
        pair = [Ball((-.01,.1,.015),.048,impedance=12.+50j),
                Ball((.10,.3,.058),.045,(3.-.05j,1.1-.02j))]
        args = (.78,np.arange(0.,180.,30.),np.linspace(0.,40.,6))
        f = fields(pair,*args,degree=6)
        g = fields(pair[::-1],*args,degree=8)
        np.testing.assert_allclose(f,g,atol=3.e-9)
        np.testing.assert_allclose(g[:,2],g[:,3],atol=1.e-11)

    def test_tilted_meridian_transform(self):
        from .blind import co_rotate,transform,FRAME,SHIFT
        g = 1.47
        a,e = np.array([34.,146.,49.,322.]),np.array([-20.,15.,61.,4.])
        r,t,q = co_rotate(a,e,FRAME)
        balls = [Ball((0.,0.,-.061),.027),Ball((0.,0.,.09),.035,(3.-.05j,1.1-.02j))]
        local = fields(balls,g,a*0.,90.-t,degree=6)
        rotated = transform(r,q,local[:,:2],SHIFT,g)
        real = [Ball(tuple(FRAME@b.center+SHIFT),b.radius,b.medium) for b in balls]
        exact = fields(real,g,a,e,degree=6)
        np.testing.assert_allclose(rotated,exact,rtol=1.e-10,atol=5.e-14)
        self.assertGreater(float(abs(rotated[:,2:]).max()),1.e-6)

    def test_meridian(self):
        from .axis_pair import fields as meridian
        from scipy.spatial.transform import Rotation
        pair = [Ball((0.,0.,-.07),.048,impedance=12.+50j),Ball((0.,0.,.068),.045,(3.-.05j,1.1-.02j))]
        args = (.78,np.arange(0.,180.,30.),np.linspace(-90.,90.,6))
        ref = fields(pair,*args,degree=7)
        got = meridian(pair,*args,degree=7,band=7)
        np.testing.assert_allclose(got,ref,rtol=0.,atol=3.e-14)
        rot = Rotation.from_rotvec([.16,-.9,.33]).as_matrix()
        rotated = [Ball(tuple(rot@b.center),b.radius,b.medium,b.impedance) for b in pair]
        ref = fields(rotated,*args,degree=7,extra=5)
        got = meridian(pair,*args,degree=7,band=7,rotation=rot)
        np.testing.assert_allclose(got,ref,rtol=0.,atol=4.e-14)
        self.assertGreater(abs(got[:,2:]).max(),.001)

    def test_near_pair(self):
        from .axis_pair import fields as meridian
        balls = [Ball((0.,0.,q*.052),.05) for q in (-1,1)]
        args = (balls,1.05,np.zeros(7),np.linspace(-90.,90.,7))
        low = meridian(*args,degree=20,band=7)
        high = meridian(*args,degree=32,band=9)
        self.assertLess(abs(high-low).max()/abs(high).max(),.001)
        np.testing.assert_allclose(high[:,2:],0.,atol=1.e-14)

    def test_external_geometry(self):
        originals = odd_meshes()
        for name,method in CLEAN.items():
            a = prepare_pec(method(),join=False)
            b = prepare_pec(originals[name])
            self.assertAlmostEqual(signed_volume(a.triangles),signed_volume(b.triangles),places=13)
