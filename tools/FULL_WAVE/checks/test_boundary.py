import unittest

import numpy as np
from fullwave import solve
from fullwave.assembly import fluxes, waves
from fullwave.boundary import opaque_maps, surface_system
from fullwave.direct import solve_blocks
from fullwave.files import frame
from fullwave.materials import C0, ETA0
from fullwave.symmetry import Symmetry, detect
from fullwave.topology import edge_index, prepare_pec, prepare_sheets, index, contacts
from .reference import fields
from .sweeps import surface
from orchestration.checks.full_wave import bodies


class Boundaries(unittest.TestCase):
    def test_sheet(self):
        t = bodies.box([0.,0.,0.], [.1,.1,.01])[[5,11]]
        m = index(t)
        k = 9.
        ghz = k*C0/(2*np.pi*1.e9)
        r, pol = frame([0., 50., 90.], [70., 15., 45.])
        for z in [0, 80+10j]:
            op, a, _, parts = surface_system(m, Symmetry(np.zeros(3)), k, 'sheet',
                                             np.array([z/ETA0]), 0., True)
            b, w = waves(m, a, k, r, pol)
            f = solve_blocks(op, parts, b, w, threads=1)
            ref = fields(t, ghz, r, pol[:, 1], sheet=z, order=8)
            np.testing.assert_allclose(f[:, 1, 1], ref, rtol=1e-4)

    def test_seam(self):
        t = bodies.box([-.1]*3, [.1]*3)
        fin = bodies.box([0.,-.06,.075], [.17,.045,.2])[[0,6]]
        both = np.vstack([t,fin])
        labels = np.repeat([0,1], [len(t),len(fin)])
        m = prepare_sheets(both,labels,np.array([False,True]))
        self.assertFalse(len(contacts(m)))
        _, order, off = edge_index(m.faces)
        j, _ = fluxes(m)
        self.assertGreater((np.diff(off)==3).sum(), 0)
        for i in np.where(np.diff(off)==3)[0]:
            s = j[order[off[i]:off[i+1]]]
            self.assertEqual(len(set(s.indices)), 2)
            np.testing.assert_array_equal(s.sum(0), 0.)

    def test_impedance(self):
        t = bodies.ball_mesh(.1, 3)
        x = solve(t, [.8], [0,30,60], options=dict(minimum=700),
                  blocks={'*':dict(minus='pec',plus='air',impedance=[25,50])}, progress=None)
        exact = .1*surface(np.array([.8*2*np.pi*1e8/C0]), (25+50j)/ETA0)[0]
        self.assertLess(np.max(abs(20*np.log10(abs(x.field[..., :2]/exact)))), .45)

    def test_partial(self):
        m = prepare_pec(bodies.ball_mesh(.1, 1))
        m.block = (m.triangles.mean(1)[:,2]>0).astype(int)
        z = np.array([0., .3+.1j])
        j, _ = fluxes(m)
        ej, mm, _ = opaque_maps(j, z[m.block])
        self.assertEqual(mm[np.repeat(m.block==0,3)].nnz, 0)
        self.assertGreater(ej[np.repeat(m.block==0,3)].nnz, 0)
        r, pol = frame([0., 26.], [45., -60.])
        values = []
        for s in [detect(m), Symmetry(np.zeros(3))]:
            op, a, b, parts = surface_system(m, s, 10., 'opaque', z, 0., False)
            rhs, receive = waves(m, a, 10., r, pol, magnetic=b)
            values.append(solve_blocks(op, parts, rhs, receive, threads=2))
        np.testing.assert_allclose(*values, atol=1e-12)
