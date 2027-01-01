"""Signed angular permutations for odd and even orders in noncircular geometry."""
from unittest import TestCase

import numpy as np

from fullwave.cyclic import cyclic_fields,matrix_modes
from fullwave.direct import Stats
from fullwave.files import frame
from fullwave.topology import index

from .lobe_geometry import detect,project_group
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
