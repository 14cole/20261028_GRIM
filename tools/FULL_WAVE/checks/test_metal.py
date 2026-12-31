import unittest
import numpy as np
from fullwave.assembly import Operator, fluxes, waves, python_waves
from fullwave.files import frame
from fullwave.direct import solve_blocks
from fullwave.symmetry import Symmetry, detect, sectors, symmetric_mesh, fold_looks
from fullwave.topology import prepare_pec, orient
from orchestration.checks.full_wave import bodies
from . import reference as ref


class Metal(unittest.TestCase):
    def test_matrix_and_excitation(self):
        r, p = frame([1., 61.], [25., 30.])
        for t in (bodies.ball_mesh(.1, 0), bodies.box([0., 0., 0.], [.1, .1, .002])):
            m = prepare_pec(t)
            a = ref.incidence(m.triangles)
            op = Operator(m, a, 10., high=True)
            z = op.submatrix(np.arange(op.size), threads=2)
            exact = ref.matrix(m.triangles, 10., order=8)
            self.assertLess(np.linalg.norm(z-exact)/np.linalg.norm(exact), 4e-5)
            b, w = waves(m, a, 10., r, p)
            np.testing.assert_allclose(b[:, ::2], a.T @ ref.incident(m.triangles, 10., r, p[:, 0]), atol=1.e-8)
            np.testing.assert_allclose(b, w)
            np.testing.assert_allclose(op.submatrix([0, 2], [0, 3]), z[np.ix_([0, 2], [0, 3])])

    def test_split(self):
        m = prepare_pec(bodies.turned(bodies.CAN, 12))
        s = detect(m)
        m = symmetric_mesh(m, s, .09, rounds=3)
        orient(m)
        a, edges = fluxes(m)
        r, p = frame(np.arange(0., 360., 30.), np.linspace(-30., 30., 12))
        b, w = waves(m, a, 12., r, p, share=.03)
        op = Operator(m, a, 12., share=.03)
        def run(sym):
            return solve_blocks(op, sectors(m, sym, a, edges), b, w, threads=2)
        whole = run(Symmetry(s.center))
        np.testing.assert_allclose(run(s), whole, atol=1.e-11)
        slow = python_waves(m, a, 12., r, p, share=.03)
        np.testing.assert_allclose(b, slow[0], atol=1.e-13)
        np.testing.assert_allclose(w, slow[1], atol=1.e-13)
        rs, ps, unfold = fold_looks(s, 12., r, p)
        b, w = waves(m, a, 12., rs, ps, share=.03)
        np.testing.assert_allclose(unfold(run(s)), whole, atol=1.e-11)

    def test_phase(self):
        t = bodies.ball_mesh(.1, 1)
        k = 2*np.pi*1.e9*.5/bodies.C0
        offset = np.array([.511, -.2, .23])
        r, p = frame([0., 90., 47.], [1., -12., 3.])
        def solve(t):
            mesh = prepare_pec(t)
            a, edges = fluxes(mesh)
            b, w = waves(mesh, a, k, r, p, share=.03)
            op = Operator(mesh, a, k, share=.03)
            return solve_blocks(op, sectors(mesh, Symmetry(np.zeros(3)), a, edges), b, w, threads=2)
        f = solve(t)
        np.testing.assert_allclose(solve(t+offset), f*np.exp(2j*k*(r@offset))[:, None, None], atol=1.e-10)
        np.testing.assert_allclose(f[:, 0, 0], bodies.ball_field(.1, .5), rtol=.06)

    def test_cached_rows(self):
        m = prepare_pec(bodies.ball_mesh(.12,1))
        a,_ = fluxes(m)
        idx = np.arange(a.shape[1])
        for share in [0.,.03,.5]:
            for sheet in [None,np.full(len(m.faces),.12+.09j)]:
                op = Operator(m,a,16.,share=share,sheet=sheet)
                op.par[12:14] = [0,0]
                op.cache = False
                raw = op.submatrix(idx,threads=2)
                op.cache = True
                op.par[12:14] = [7,1]
                fast = op.submatrix(idx,threads=3)
                np.testing.assert_allclose(fast,raw,rtol=1.e-11,atol=1.e-13)
                np.testing.assert_allclose(op.submatrix(idx[::4],idx[::3]),raw[::4,::3],
                                           rtol=1.e-11,atol=1.e-13)

    def test_higher_order_paired(self):
        t = bodies.ball_mesh(.1,1)
        m = prepare_pec(np.concatenate([t,t+[1.,.1,0.]]))
        a,_ = fluxes(m)
        for share in (0.,.03):
            for high in (True,False):
                op = Operator(m,a,13.,high=high,share=share)
                rows = np.arange(0,op.size,8)
                fast = op.submatrix(rows,threads=2)
                op.par[11] = 0.
                plain = op.submatrix(rows,threads=1)
                np.testing.assert_allclose(fast,plain,atol=2.e-13,rtol=1.e-10)
