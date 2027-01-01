"""Independent constant and rotating fields, reciprocal tensors and sampled gradients."""
from unittest import TestCase

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import prism_laws as laws,prisms as fem
from fullwave.topology import index
from orchestration.checks.full_wave import bodies


P = np.array([[1.2,-1.3,.4],[2.,.5,-.2],[.2,.8,.4]])
Q = P+[.5,-.2,.9]
E = np.array([[2.4-.15j,-.5,.71],[-.5,1.7-.1j,.3],[.71,.3,1.93-.03j]])
U = np.array([[1.3-.07j,.04,.1],[.04,1.26-.06j,-.2],[.1,-.2,1.1-.12j]])


def samples(p,q,offset,spin):
    """Line integrals of E(x) = offset + spin × x along the nine local edges."""
    a = np.vstack((p[fem.J],q[fem.J],p))
    b = np.vstack((p[fem.K],q[fem.K],q))
    return np.einsum('ij,ij->i',offset+np.cross(spin,(a+b)*.5),b-a)


def tensor(e=E,m=U):
    return [laws.Property(lambda x,g,w=w:w,1.,'.',key) for key,w in [('eps',e),('mu',m)]]


class Laws(TestCase):
    def test_integrals(self):
        a = np.array([.36,-.2,.85])
        b = np.array([-.7,-.32,.4])
        e = samples(P,Q,a,np.zeros(3))
        h = samples(P,Q,np.zeros(3),b)
        k = 3.8
        out,v,_ = fem.element(P[None],Q[None],k,*tensor(),4)
        z = out[0]
        np.testing.assert_allclose(z,z.T,atol=1.e-13)
        self.assertGreater(np.linalg.eigvalsh(z.imag).min(),0.)
        np.testing.assert_allclose(e@z@e,-k*k*v*(a@E@a),atol=1.e-13)
        curl,_,_ = fem.element(P[None],Q[None],0.,*tensor(),4)
        np.testing.assert_allclose(curl[0]@e,0.,atol=1.e-13)
        np.testing.assert_allclose(h@curl[0]@h,4.*v*(b@np.linalg.solve(U,b)),atol=1.e-13)
        # An active rotation of both tensors and the cell leaves the edge matrix unchanged.
        rot = Rotation.from_rotvec([.31,.5,-.85]).as_matrix()
        local = tensor(rot@E@rot.T,rot@U@rot.T)
        y,_,_ = fem.element((P@rot.T)[None],(Q@rot.T)[None],k,*local,4)
        np.testing.assert_allclose(y,out,atol=1.e-13)

    def test_gradient(self):
        spec = {'eps':dict(axis='x',at_m=[0.,4.],values=[1.,5.]),'mu':1.}
        material = laws.media_at({'m':spec,'n':dict(spec)},'.',1.)
        self.assertEqual(material['m'],material['n'])
        a = np.array([-.2,.8,.5])
        u = samples(P,Q,a,np.zeros(3))
        record = laws.Samples()
        z,v,_ = fem.element(P[None],Q[None],2.,*material['m'],3,samples=record)
        mean = np.vstack((P,Q)).mean(0)
        np.testing.assert_allclose(u@z[0]@u,-4.*v*(1.+mean[0])*(a@a))
        self.assertEqual(record.n,18)
        self.assertGreater(record.difference[0],.15)
        self.assertEqual(record.difference[1],0.)

    def test_conforming(self):
        m = index(bodies.ball_mesh(1.,1))
        dom = fem.shell(np.array([m.points,m.points*1.03]),m.faces)
        e,u = 1.78-.11j,.95-.04j
        scalar,_ = fem.assemble(dom,5.,[(e,u)])
        direct,log = fem.assemble(dom,5.,[tensor(e,u)],batch=17)
        np.testing.assert_allclose(direct.toarray(),scalar.toarray(),rtol=1.e-13,atol=2.e-12)
        d, = log['tensor_intervals']
        self.assertAlmostEqual(d['index'],np.sqrt(abs(e*u)))
        self.assertEqual(d['sites'],18*len(m.faces))
        self.assertEqual(d['eps_change'],0.)

    def test_transformation(self):
        from .transformed_layer import CASES,CENTER,CORE,AXIS,metric
        x = np.array([[.06,.07,.04],[-.044,.08,-.05]])+CENTER
        for g,d,s,t in CASES.values():
            b = CORE+d
            def virtual(a):
                p = a-CENTER
                r = np.linalg.norm(p,axis=1)
                rot = Rotation.from_rotvec(AXIS*(t*(r/b-1.))[:,None])
                return rot.apply(p)*((b+s*(r-b))/r)[:,None]+CENTER
            h = 1.e-6
            jac = np.stack([(virtual(x+v*h)-virtual(x-v*h))/(2.*h)
                            for v in np.eye(3)],axis=-1)
            mapped = jac@metric(x,b,s,t)@jac.transpose(0,2,1)
            np.testing.assert_allclose(mapped,np.linalg.det(jac)[:,None,None]*np.eye(3),
                                       atol=5.e-10,rtol=5.e-10)

    def test_refuse(self):
        for bad,msg in ((1.+.01j,'Active'),(-1.,'positive'),(np.nan,'finite'),
                        (np.triu(E),'reciprocal'),(np.diag([1.,0.,1.]),'positive')):
            with self.assertRaisesRegex(ValueError,msg):
                fem.element(P[None],Q[None],1.,*tensor(E,bad),3)
        with self.assertRaises(InterruptedError):
            fem.element(P[None],Q[None],1.,*tensor(),3,cancel=lambda:True)
        with self.assertRaisesRegex(ValueError,'both'):
            fem.element(P[None],Q[None],1.,*tensor()[:1],1.,3)
