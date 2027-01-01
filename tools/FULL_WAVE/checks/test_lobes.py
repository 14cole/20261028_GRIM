"""Signed angular permutations for odd and even orders in noncircular geometry."""
from unittest import TestCase

import numpy as np

from fullwave.cyclic import cyclic_fields,matrix_modes
from fullwave.direct import Stats
from fullwave.files import frame
from fullwave.topology import index

from fullwave.dihedral import detect,project_group
from .lobes import blank,build,part
from .modal_pair import compute,mirror


class Wedges(TestCase):
    def test_shape(self):
        for n in (3,4,5,6,7,8,12):
            a = index(blank(n))
            b = index(blank(n,fold=True))
            for source in (a,b):
                wedge = detect(source)
                self.assertEqual(wedge.count,n)
                self.assertEqual(wedge.order,len(list(wedge.transforms())))
                self.assertLess(wedge.error,1.e-12)
                self.assertEqual(wedge.axis,2)
            a.block[-1] = 19
            self.assertIsNone(detect(a))
            b.points[1] += [.00001,0.,0.]
            self.assertIsNone(detect(b))
        with self.assertRaises(InterruptedError):
            detect(a,lambda:True)

    def test_point_on_axis(self):
        mesh,p,_ = part(3)
        x = mesh.points-p.center
        r = np.linalg.norm(x[:,p.pair],axis=1)
        self.assertEqual(int((r<1.e-15).sum()),2)
        mesh.points[0] += .0001
        with self.assertRaisesRegex(ValueError,'rotated vertex'):
            project_group(mesh,p)

    def test_fields(self):
        r,pol = frame([0.,11.,-52.,200.],[10.,-34.,33.,-7.])
        for n,kind,tx in ((3,'pec',None),(4,'loaded',frame(76.,47.)),(5,'sheet',None)):
            m,p,op,j,u,modes = build(n,27.,kind,.047)
            f,x,_ = compute(op,m,j,u,modes,r,pol,tx,'dense',1)
            v,y,stats = compute(op,m,j,u,modes,r,pol,tx,'paired',1)
            z,_,_ = cyclic_fields(m,j,u,op,modes,r,pol,tx,1,Stats(),interpolate=False)
            np.testing.assert_allclose(y,x,atol=1.e-10)
            np.testing.assert_allclose(v,f,atol=1.e-12)
            np.testing.assert_allclose(z.reshape(-1,4)[:,[0,3,1,2]],f,atol=1.e-12)
            self.assertLess(stats['defect'],1.e-11)
            self.assertEqual(stats['factors'],n//2+1)
            reflector = mirror(m,modes,op,p.reflection())
            a = matrix_modes(op,modes,1,None,Stats())
            a[1,0,0] += .01
            self.assertGreater(reflector.defect(1,a),1.e-6)


    def test_public_solver(self):
        """Audit the internal Fourier solution against independently assembled dense rows."""
        from unittest.mock import patch
        from fullwave import solve
        from .lobes import geometry
        opts = dict(minimum=40,grading=.82,algorithm='dihedral',threads=1)
        def verify(mesh,j,u,op,modes,r,pol,tx,threads,*args):
            answer = cyclic_fields(mesh,j,u,op,modes,r,pol,tx,threads,*args)
            dense,_,_ = compute(op,mesh,j,u,modes,r,pol,tx,'dense',threads)
            np.testing.assert_allclose(answer[0].reshape(-1,4)[:,[0,3,1,2]],dense,atol=1.e-11)
            return answer
        for n in (3,4,5,6):
            args = {}
            if n==4:
                args['blocks'] = {'*':dict(minus='pec',plus='air',impedance=[25,50])}
                args['transmitter'] = [36.,17.]
            if n==5:
                args['blocks'] = {'*':dict(sheet=[31,6])}
            if n==6:
                args['blocks'] = {'*':dict(minus='resin',plus='air')}
                args['materials'] = dict(resin=dict(eps=1.04,mu=1.))
            with patch('fullwave.cyclic.cyclic_fields',side_effect=verify) as call:
                result = solve(geometry(n,flat=n==5),[.8],[4,13,26,90],[0.,25.],
                               progress=None,options=opts,**args)
            self.assertEqual(call.call_count,2 if n==6 else 1)
            a = result.diagnostics[0]
            d = a['dihedral']
            self.assertEqual(a['algorithm'],'dihedral')
            self.assertEqual(d['order'],n)
            self.assertEqual(a['active_modes'],n)
            self.assertEqual(d['factors'],n//2+1)
            self.assertEqual(d['factors']*(2 if n==6 else 1),len(a['factors']))
            self.assertEqual(d['rotated_rows'],min(a['rows'],16))
            self.assertLess(max(d['rotation_relative'],d['reflection_relative']),1.e-10)
            if n==6:
                ref = a['air_reference']['reference_dihedral']
                self.assertEqual(ref['factors'],d['factors'])

    def test_refuse(self):
        from fullwave import solve
        from .lobes import geometry
        t = geometry(3)
        def run(**kw):
            solve(t,[.9],[15.],progress=None,plan=True,
                  options=dict(algorithm='dihedral',minimum=40,threads=1,**kw))
        for opts in (dict(symmetry=False),dict(mirror_rings=True),dict(smooth_rings=True),
                     dict(precision='mixed'),dict(scratch_dir='.'),dict(volume_cells=18)):
            with self.assertRaises(ValueError):
                run(**opts)
        t[np.all(t==t[0,1],axis=2)] += [0.,1.e-5,0.]
        with self.assertRaisesRegex(ValueError,'labeled sectors'):
            run()

    def test_assembly_checks(self):
        from fullwave.dihedral import check_pairs,check_rotation
        m,p,op,j,u,modes = build(3,24.)
        modes.pair = mirror(m,modes,op,p.reflection())
        stats = Stats()
        z = matrix_modes(op,modes,1,None,stats)
        z[1,0,0] += .01
        with self.assertRaisesRegex(ValueError,'Reflection'):
            check_pairs(modes,z,None,stats.modal)
        rows = op.submatrix(modes.rows[:1])[:,modes.index]*modes.sign
        rows[0,0,0] += .01
        with self.assertRaisesRegex(ValueError,'Rotation'):
            check_rotation(op,modes,0,rows,1,None,stats.modal)
        with self.assertRaises(InterruptedError):
            check_rotation(op,modes,0,rows,1,lambda:True,stats.modal)
