"""Every queried sparse-map entry and all assembled values must be identical."""
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse import block_diag,random as sparse_random

from fullwave.assembly import fluxes,Operator
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh
from .row_windows import Lookup,validate,pick


class Windows(unittest.TestCase):
    def test_indices(self):
        rng = np.random.default_rng(173)
        nt,n = 128,513
        for both in (1,2):
            for density in (0.,.004,.03):
                a = sparse_random(3*nt*both,n,density=density,format='csr',random_state=123)
                # Source/test duplication occurs in pilot rows and ID controls.
                for kind in ('fixed','slice'):
                    op = Lookup(a,nt,kind)
                    for width in (0,1,37,507):
                        ids = rng.integers(0,n,size=width)
                        for side in ('source','test'):
                            validate(pick.original(a,nt,ids),op(side,ids),nt)

    def test_kernel(self):
        m = index(ball_mesh(.103,1))
        a,_ = fluxes(m)
        rng = np.random.default_rng(75)
        for dual in (False,True):
            mapping = block_diag([a,a],format='csr') if dual else a
            n = mapping.shape[-1]
            # Include a variant with nonuniform valence.
            for case in ('basic','sparse'):
                basis = mapping.copy()
                if case=='sparse':
                    basis.data[::5] = 0.
                    basis.eliminate_zeros()
                op = Operator(m,basis,20.,share=0. if dual else .03,both=dual)
                rows = rng.integers(n,size=41)
                cols = rng.integers(n,size=107)
                control = op.submatrix(rows,cols)
                lookup = Lookup(op.map,op.nt,'fixed')
                self.assertEqual(lookup.width==2,case=='basic')
                def select(index,source):
                    return lookup('source' if source else 'test',index)
                with patch.object(op,'_select',select):
                    got = op.submatrix(rows,cols,threads=4)
                    np.testing.assert_array_equal(got,control)
