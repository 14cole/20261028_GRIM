"""Low-frequency dense electric system on closed surfaces, holes and junctions."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix

from fullwave import loop_tree as lt,solve
from fullwave.assembly import Operator,fluxes,waves
from fullwave.files import frame
from fullwave.materials import C0
from fullwave.topology import prepare_pec,index
from orchestration.checks.full_wave.bodies import ball_mesh,box,turned

from .flange import model
from .long_wave import R,CENTER,truth,directions


def examples():
    body = box([-.07]*3,[.07]*3)
    pair = np.vstack([body,body+[.21,.01,.02]])
    a = np.linspace(0.,2*np.pi,9)
    ring = turned(list(zip(.06+.02*np.cos(a),.02*np.sin(a))),10)
    plate = np.array([[[0.,0.,0.],[.1,0.,0.],[.1,.12,0.]],
                      [[.1,.12,0.],[0.,.12,0.],[0.,0.,0.]]])
    multi = np.asarray([[[0.,0.,0.],[0.,0.,.1],v] for v in
                        [[.1,0.,.05],[0.,.1,.05],[-.1,0.,.05],[0.,-.1,.05]]])
    return body,pair,ring,plate,multi


class Tree(TestCase):
    def test_graph(self):
        for t,components in zip(examples(),[1,2,1,1,1]):
            mesh = index(t)
            j,_ = fluxes(mesh)
            n = j.shape[1]
            loops,tree = lt.cycles(j)
            d = sum(j[i::3] for i in range(3))
            self.assertEqual(len(tree),len(t)-components)
            self.assertEqual(loops.shape,(n,n-len(tree)))
            self.assertFalse((d@loops).nnz)
            full = np.column_stack([loops.toarray(),np.eye(n)[:,tree]])
            self.assertEqual(np.linalg.matrix_rank(full),n)
        with self.assertRaisesRegex(ValueError,'opposite pair'):
            lt.cycles(csr_matrix(np.eye(3)))
        with self.assertRaises(InterruptedError):
            lt.cycles(j,cancel=lambda:True)

    def test_congruence(self):
        q = prepare_pec(ball_mesh(R,1)+CENTER)
        j,_ = fluxes(q)
        loops,tree = lt.cycles(j)
        k,h = .9,.03
        op = Operator(q,j,k)
        n = op.size
        z = op.submatrix(np.arange(n))
        saved = op.par.copy()
        v,s = lt.potentials(op,h,1,None)
        np.testing.assert_array_equal(saved,op.par)
        delta = k*h
        np.testing.assert_allclose(z,delta*v+s/delta,rtol=1.e-10,atol=1.e-13)
        u = np.column_stack([loops.toarray(),delta*np.eye(n)[:,tree]])
        transformed = lt.transform(v,s,loops,tree,delta,None)
        np.testing.assert_allclose(transformed,u.T@z@u/delta,rtol=1.e-9,atol=2.e-11)
        r,p = frame([1.,32.,147.],[0.,11.,-5.])
        w = lt.projection(q,j,k,r,p,loops,tree,h,None)
        ref = u.T@waves(q,j,k,r,p,threads=1)[0]/delta
        np.testing.assert_allclose(w,ref,rtol=1.e-10,atol=1.e-13)
        for f in (lambda:lt.transform(v,s,loops,tree,delta,lambda:True),
                  lambda:lt.projection(q,j,k,r,p,loops,tree,h,lambda:True)):
            with self.assertRaises(InterruptedError):
                f()

    def test_ordinary(self):
        box1,pair,ring,plate,multi = examples()
        common = dict(azimuths=[12.,51.],elevations=[23.],frequencies=[.02],progress=None)
        cfg = dict(share=0.,threads=1,minimum=80,symmetry=False)
        bare = {'*':dict(sheet=0.)}
        for t,blocks in [(box1,None),(pair,None),(ring,None),(plate,bare),(multi,bare),model('short',0.,10)]:
            with self.subTest(blocks=blocks,triangles=len(t)):
                a = solve(t,**common,blocks=blocks,options=dict(cfg,algorithm='dense'))
                b = solve(t,**common,blocks=blocks,options=dict(cfg,algorithm='loop_tree'))
                self.assertEqual(a.diagnostics[0]['dof'],b.diagnostics[0]['dof'])
                self.assertLess(abs(a.field-b.field).max(),1.e-7*abs(b.field).max())
                self.assertGreater(abs(b.field).max(),1.e-10)
                self.assertLess(b.diagnostics[0]['relative_residual'],1.e-9)

    def test_small(self):
        az,el,tx = directions(False)
        sizes = [2.e-10,2.e-6]
        out = solve(ball_mesh(R,3)+CENTER,[x*C0/(2.e9*np.pi*R) for x in sizes],az,el,
                    transmitter=tx,progress=None,options=dict(minimum=300,threads=1))
        for i,(x,d) in enumerate(zip(sizes,out.diagnostics)):
            self.assertEqual(d['algorithm'],'loop_tree')
            self.assertEqual(d['loop_tree']['tree']+d['loop_tree']['loops'],d['dof'])
            self.assertEqual(d['residual_type'],'scaled loop and tree')
            self.assertLess(d['relative_residual'],1.e-9)
            f = out.field[:,:,i].reshape(-1,4)
            y = truth('pec',x)
            self.assertLess(abs(f-y).max(),.03*abs(y).max())

    def test_shift(self):
        t = box([-.08]*3,[.08]*3)
        a,e = [11.,27.,95.],[24.]
        v = np.array([.75,-.56,1.375])
        f = 1.e-5
        def evaluate(shape):
            return solve(shape,[f],a,e,progress=None,
                         options=dict(minimum=100,threads=1,symmetry=False)).field[:,0,0]
        first = evaluate(t)
        shifted = evaluate(t+v)
        direction = frame(a,e*len(a))[0]
        phase = np.exp(4j*np.pi*f*1.e9/C0*(direction@v))
        self.assertLess(abs(shifted-phase[:,None]*first).max(),5.e-7*abs(first).max())

    def test_budget_and_guards(self):
        t = box([-.1]*3,[.1]*3)
        def run(f=1.e-6,blocks=None,**settings):
            return solve(t,[f],[3.],blocks=blocks,progress=None,options=dict(minimum=100,**settings))
        for f,opts in [(1.e-15,{}),(.5,dict(algorithm='loop_tree')),(1.e-6,dict(algorithm='dense')),
                       (1.e-6,dict(blocks={'*':dict(minus='pec',plus='air',impedance=3.)})),
                       (1.e-6,dict(precision='mixed'))]:
            with self.subTest(f=f,opts=opts),self.assertRaises(ValueError):
                run(f,**opts)
        with patch.object(lt,'potentials',side_effect=AssertionError('Should stop before assembly')):
            with self.assertRaisesRegex(ValueError,'budget'):
                run(memory_gb=.05)

    def test_audit(self):
        t = ball_mesh(R,1)
        out = solve(t,[.01],[0.,25.],progress=None,options=dict(
            algorithm='loop_tree',minimum=100,threads=1,power_check='lossless',verify=True))
        info = out.diagnostics[0]
        self.assertIn('coarser',info)
        self.assertIn('interior',info)
        self.assertLess(info['power_check']['relative_violation'],.02)
        self.assertEqual(info['algorithm'],info['coarser']['algorithm'])

    def test_dipole(self):
        t = ball_mesh(R,1)
        out = solve(t,[1.e-7],[20.,88.],[21.],progress=None,
                    options=dict(minimum=120,threads=1,power_check='lossless'))
        d = out.diagnostics[0]
        self.assertTrue(d['power_check']['extinction_uncertain'])
        self.assertLess(d['dipole_check']['relative_change'],1.e-6)
        self.assertTrue(any('extinction' in a for a in d['alerts']))
        # In the conducting Rayleigh limit the magnetic polarizability
        # is half the electric polarizability.
        q = d['dipole_check']
        ratio = q['electric_m2']['diagonal'][0]/q['magnetic_m2']['diagonal'][0]
        self.assertTrue(3.<ratio<5.)
