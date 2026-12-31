"""Do modal orbits preserve every hidden trace and every seam current?"""
import unittest
import numpy as np
from fullwave import Options
from fullwave.assembly import waves
from fullwave.cyclic import cyclic_fields
from fullwave.direct import solve_blocks,Stats
from fullwave.files import frame
from fullwave.solver import _model,_preflight,_input
from orchestration.checks.full_wave import bodies
from .ghost_compare import mesh


class ModalRegions(unittest.TestCase):
    def compare(self,obj,blocks,materials):
        opts = Options(minimum=20,algorithm='cyclic',spacing=.23,threads=2)
        sc = _model(*_input(obj,'m'),blocks,materials,'.',opts,None,.21)
        p = _preflight(sc,.21,4,opts,None,None)
        self.assertEqual(p.diagnostics['algorithm'],'cyclic')
        self.assertEqual(p.modes.profile.count,12)
        r,pol = frame([17.,36.,97.,123.],[4.,8.,46.,-18.])
        a,_,_ = cyclic_fields(p.mesh,p.electric,p.magnetic,p.operator,p.modes,
                              r,pol,None,2,Stats())
        b,w = waves(p.mesh,p.electric,p.k,r,pol,magnetic=p.magnetic,threads=2)
        full = solve_blocks(p.operator,p.blocks,b,w,threads=2)
        np.testing.assert_allclose(a,full,atol=2.e-11,rtol=1.e-9)

    def test_buried_currents(self):
        for name in ('cap','layer','partition'):
            with self.subTest(name=name):
                obj,kw = mesh(name,12)
                self.compare(obj,**kw)

    def test_screen(self):
        obj,kw = mesh('partition',12)
        kw['blocks']['0']['sheet'] = 93.-18j
        self.compare(obj,**kw)

    def test_sheet(self):
        t = bodies.turned([(0.,0.),(.07,0.)],12)
        self.compare(t,{'*':dict(sheet=33.+11j)},{})
        # A single exceptional panel must disable modal reduction.
        from fullwave import solve
        tags = np.zeros(len(t),int)
        tags[0] = 1
        with self.assertRaisesRegex(ValueError,'polygon rings'):
            solve((t,tags,('a','b')),[.3],[1.],plan=True,
                  blocks={'a':dict(sheet=0.),'b':dict(sheet=55.)},
                  options=dict(algorithm='cyclic'),progress=None)


if __name__=='__main__':
    unittest.main()
