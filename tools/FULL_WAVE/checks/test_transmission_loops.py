"""Low-frequency coupled charge bases and the material field at the origin."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from scipy.sparse import csc_matrix

from fullwave import solve
from fullwave import transmission_loops as tl
from fullwave.files import frame
from fullwave.materials import C0
from fullwave.regions import prepare_regions, sides, transmission_system
from fullwave.symmetry import Symmetry
from orchestration.checks.full_wave.bodies import box

from .test_regions import divided_box
from .test_loop_tree import examples
from .long_wave import job, truth


def system():
    t, labels, specs = divided_box()
    mesh, joint = prepare_regions(t,labels,specs)
    assert joint
    media = dict(air=(1.,1.), left=(2.2-.06j,1.2), right=(2.65,1.05-.01j))
    operator, j, m, _ = transmission_system(
        mesh,Symmetry(np.zeros(3)),.5,sides(specs),media,False,None)
    return mesh,operator,j,m


class MaterialTree(TestCase):
    def test_balanced_junction(self):
        mesh,op,j,m = system()
        self.assertEqual(tl.check_skins(mesh,op,None),3)
        electric,magnetic = tl.bases(op,j,m,None)
        links = []
        for a in electric,magnetic:
            rows,cycles = a.loops.shape
            self.assertGreater(cycles,0)
            self.assertEqual(rows,cycles+len(a.tree))
            change = np.column_stack((a.loops.toarray(),np.eye(rows)[:,a.tree]))
            self.assertEqual(np.linalg.matrix_rank(change),rows)
            links.append(change)
        # Every regional electric and magnetic loop is individually
        # charge free. No cancellation between sides may be needed.
        ne = len(links[0])
        for child in op.ops:
            d = sum(child.map[i::3] for i in range(3))
            self.assertFalse((d[:,:ne]@electric.loops).nnz)
            self.assertFalse((d[:,ne:]@magnetic.loops).nnz)
        with self.assertRaises(InterruptedError):
            tl.bases(op,j,m,lambda:True)
        with self.assertRaisesRegex(ValueError,'unit charge'):
            tl.independent(csc_matrix([[2.],[3.]]),None)

    def test_transformation(self):
        mesh,op,j,m = system()
        e,h = tl.bases(op,j,m,None)
        step = .055
        scale = op.k0*step
        a,b = tl.integrated(op,step,1,None)
        ordinary = op.submatrix(np.arange(op.size),threads=1)
        ne = e.loops.shape[0]
        z = tl.transform(a.copy(),b.copy(),e,h,scale,None)
        # Form the direct congruence for this small mesh, replacing
        # only the loop-loop curl by its analytically subtracted value.
        from scipy.linalg import block_diag
        def matrix(part):
            n = part.loops.shape[0]
            return np.column_stack([part.loops.toarray(),scale*np.eye(n)[:,part.tree]])
        u = block_diag(matrix(e),matrix(h))
        ref = u.T@ordinary@u/scale
        i,j = slice(e.loops.shape[1]),slice(ne,ne+h.loops.shape[1])
        direct = u.T@b@u/scale
        ref[i,j], ref[j,i] = direct[i,j],direct[j,i]
        np.testing.assert_allclose(z,ref,rtol=2.e-10,atol=2.e-11)
        with self.assertRaises(InterruptedError):
            tl.transform(a,b,e,h,scale,lambda:True)

    def test_topology(self):
        ring = examples()[2]
        opts = dict(minimum=50,threads=1,symmetry=False)
        data = dict(blocks={'*':dict(minus='a',plus='air')},materials={'a':dict(eps=2.)})
        with self.assertRaisesRegex(ValueError,'handle|pinched'):
            solve(ring,[1.e-6],[10.],progress=None,plan=True,options=opts,**data)
        with patch.object(tl,'integrated',side_effect=AssertionError("Should stop before assembly")):
            with self.assertRaisesRegex(ValueError,'budget'):
                solve(box([0.]*3,[.12]*3),[1.e-6],[10.],progress=None,
                      options=dict(opts,memory_gb=.04),**data)

    def test_sphere(self):
        args = job('dielectric',2.e-8,180)
        args['options'].update(power_check='passive',interior_points=3)
        out = solve(**args)
        d = out.diagnostics[0]
        self.assertEqual(d['algorithm'],'loop_tree')
        self.assertEqual(d['loop_tree']['regional_skins'],2)
        self.assertLess(d['relative_residual'],1.e-9)
        self.assertLess(d['dipole_check']['relative_change'],1.e-6)
        self.assertTrue(d['power_check']['extinction_uncertain'])
        y = truth('dielectric',2.e-8)
        self.assertLess(abs(out.field.reshape(-1,4)-y).max()/abs(y).max(),.09)

    def test_near_air_junction(self):
        t,labels,spec = divided_box()
        names = ('a','b','cut')
        f,s = 1.e-6,1.e-4
        law = np.array([1.-.05j,.4-.1j])
        media = {name:dict(eps=1.+s*v) for name,v in zip(('left','right'),law)}
        az,el = [7.,41.,75.,172.],[16.]
        r = solve((t,labels,names),[f],az,el,materials=media,blocks=dict(zip(names,spec)),
                  progress=None,options=dict(threads=1,minimum=60,power_check='passive'))
        d = r.diagnostics[0]
        self.assertEqual(d['air_reference']['reference_loop_tree']['regional_skins'],3)
        self.assertLess(d['dipole_check']['relative_change'],1.e-5)
        # Born response at low contrast of the two touching cubes.
        q = frame(az,el)[0]
        k = 2.e9*np.pi*f/C0
        expect = .001*(np.exp(.1j*k*q[:,0,None]*[-1.,1.])@law)*(s*k*k/(4*np.pi))
        ref = expect[:,None]*[1.,1.,0.,0.]
        self.assertLess(np.max(abs(r.field[:,0,0]-ref))/np.max(abs(ref)),.06)


    def test_terminated_and_buried(self):
        metal = box([0.]*3,[.1]*3)
        labels = np.zeros(len(metal),int)
        labels[[5,11]] = 1
        top = dict(mesh=(metal,labels,('base','top')),
                   blocks={'base':dict(minus='pec',plus='air'),
                           'top':dict(minus='pec',plus='air',
                                      layers=[dict(material='d',thickness_m=.01)])},
                   materials=dict(d=dict(eps=2.-.03j,mu=1.2)))
        t,idx,spec = divided_box()
        names = ('a','b','cut')
        joint = dict(mesh=(t,idx,names),blocks=dict(zip(names,spec)),
                     materials=dict(left=dict(eps=2.2-.01j,mu=1.17),right=dict(eps=1.6,mu=1.24-.03j)))
        for geometry,tx in ((top,None),(joint,(45.,8.))):
            with self.subTest(transmitter=tx):
                def sample(algorithm,f):
                    out = solve(**geometry,frequencies=[f],azimuths=[20.,65.,110.],
                                elevations=[8.,60.],transmitter=tx,progress=None,
                                options=dict(threads=1,minimum=80,symmetry=False,algorithm=algorithm))
                    d = out.diagnostics[0]
                    if algorithm!='dense':
                        self.assertEqual(d['loop_tree']['regional_skins'],2 if tx is None else 3)
                    return out.field/f**2
                ordinary = sample('dense',.02)
                balanced = sample('loop_tree',.02)
                limit = sample('auto',2.e-8)
                # At the overlap, replacing a numerically integrated
                # static zero causes a small quadrature change. Towards
                # DC expect finite dipoles and a diminishing origin phase.
                self.assertLess(np.max(abs(ordinary-balanced))/np.max(abs(ordinary)),.002)
                self.assertLess(np.max(abs(limit-balanced))/np.max(abs(balanced)),.08)
