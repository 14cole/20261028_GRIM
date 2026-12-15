"""Independent checks for smooth P1 flux integration and its applicability."""
import os
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import hankel2

from ghost_backend.execution import cpu
from ghost_backend.execution.options import direct_flux_enabled, execution_scope
from ghost_backend.twod import operators
from ghost_backend.twod.assembly import direct_flux as flux, kernels
from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
from ghost_backend.twod.assembly.kernels import KernelTable
from ghost_backend.twod.assembly.native import far
from ghost_backend.twod.geometry import LinearNode, LinearElement, LinearMesh


def loops(count=40, gap=.41):
    nodes, elements = [], []
    theta = np.arange(count) * (-2*np.pi/count)
    for j in range(2):
        xy = np.column_stack((.1*np.cos(theta) + j*gap, .09*np.sin(theta) + j*.012))
        nodes.extend(LinearNode(p, (j, i)) for i, p in enumerate(xy))
        for i, a in enumerate(xy):
            b = xy[(i+1) % count]
            length = np.linalg.norm(b-a)
            t = (b-a)/length
            ids = (j*count+i, j*count+(i+1) % count)
            elements.append(LinearElement('loop', 3, 0, j+1, 0, ids, a, b, (a+b)/2,
                t, np.array([t[1], -t[0]]), length, len(elements)))
    return LinearMesh(nodes, elements)


def plan(mesh, k=2., mask=None):
    g = AssemblyGeometry(mesh)
    if mask is None:
        mask = np.ones(len(g.elements), bool)
    return flux.plan(g.elements, g.node_ids, g.lengths, len(mesh.nodes), [mask], [True],
                     k, 3., 40., g)


def reference(mesh, i, j, k):
    # Independent 12-point Gauss integration over each of the four support pairs.
    x, w = np.polynomial.legendre.leggauss(12)
    x, w = (x+1)/2, w/2

    def parts(index):
        for e in mesh.elements:
            if index in e.node_ids:
                point = (1-x[:, None])*e.p0 + x[:, None]*e.p1
                yield e.normal, point, w*e.length*(x if index == e.node_ids[1] else 1-x)

    answer = 0j
    for no, a, wa in parts(i):
        for ns, b, wb in parts(j):
            d = a[:, None, :] - b
            r = np.linalg.norm(d, axis=2)
            # H0'' = (H2-H0)/2. This avoids the implementation's recurrence.
            rr = .125j*k*k*(hankel2(2, k*r)-hankel2(0, k*r))
            t = -.25j*k*hankel2(1, k*r)/r
            p = ((d @ no)/r)*((d @ ns)/r)
            answer += wa @ (p*rr + (no@ns - p)*t) @ wb
    return answer


@patch.dict(os.environ, GHOST_2D_DIRECT_FLUX='1')
class DirectFlux(unittest.TestCase):
    def test_default_and_invalid_settings(self):
        with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX=''):
            self.assertFalse(direct_flux_enabled())
            self.assertIsNone(plan(loops()))
        with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX='yes'):
            with self.assertRaisesRegex(ValueError, 'DIRECT_FLUX'):
                with execution_scope({}):
                    pass

    def test_unsupported_topologies_and_frequency(self):
        self.assertIsNotNone(plan(loops()))
        self.assertIsNone(plan(loops(), 5.))
        self.assertIsNone(plan(loops(), 2.+.05j))
        self.assertIsNone(plan(loops(gap=120), 2.-1.j))
        for attr, val in [('seg_type', 1), ('seg_type', 5), ('pos_mat', 9),
                          ('normal', -loops().elements[0].normal)]:
            m = loops()
            setattr(m.elements[0], attr, val)
            self.assertIsNone(plan(m), attr)
        m = loops()
        m.elements.pop()
        self.assertIsNone(plan(m))
        m = loops()
        m.elements[0].node_ids = (1, 0)
        self.assertIsNone(plan(m))

    def test_boundary_requires_complete_hats(self):
        m = loops()
        self.assertIsNotNone(plan(m, mask=np.arange(80) < 40))
        self.assertIsNone(plan(m, mask=np.arange(80) < 39))
        xy, h, reach = policy = plan(m)
        g = AssemblyGeometry(m)
        for left in np.array_split(np.arange(80), 9):
            for right in np.array_split(np.arange(80), 11):
                r, s = g.node_ids[left], g.node_ids[right]
                dist = np.linalg.norm(g.centers[left, None] - g.centers[right], axis=-1)
                actual = flux.selection(policy, r, s, dist)
                expected = np.stack([np.linalg.norm(xy[r[:, a], None]-xy[s[:, b]], axis=-1) >= reach
                                     for a in range(2) for b in range(2)])
                np.testing.assert_array_equal(np.broadcast_to(actual, expected.shape), expected)
                self.assertFalse(np.any(expected & (dist < 3*h)))

    def test_reciprocity_compact_near_and_separated(self):
        m = loops()
        k = 2.-.17j
        f = operators._assemble_linear_hypersingular_matrix
        g = AssemblyGeometry(m)
        with execution_scope(dict(assembly_threads=1, blas_threads=1)):
            with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX='0'):
                original = f(m, k)
            with patch.object(flux, 'selection', wraps=flux.selection) as select:
                actual = f(m, k, prepared_geometry=g)
                self.assertTrue(select.called)
            with patch.object(operators, '_NATIVE_FAR', False):
                sub = f(m, k, output_node_ids=([0, 8, 20], [42, 51, 60]),
                        prepared_geometry=g).values
        np.testing.assert_array_equal(actual[:40, :40], original[:40, :40])
        np.testing.assert_allclose(actual, actual.T, rtol=2.e-11, atol=3.e-15)
        np.testing.assert_allclose(sub, actual[np.ix_([0, 8, 20], [42, 51, 60])],
                                   rtol=3.e-10, atol=2.e-15)
        for i, j in ((20, 40), (8, 42), (20, 51), (11, 76)):
            self.assertLess(abs(actual[i, j]-reference(m, i, j, k)), 2.e-17)

    def test_native_and_numpy_mixed_normal_contractions(self):
        m = loops()
        for k in (1.5, 1.3-.4j):
            g = AssemblyGeometry(m)
            table = KernelTable(k, g.domain_upper)
            for order in (4, 6, 9):
                x, w = np.polynomial.legendre.leggauss(order)
                x, w = (x+1)/2, w/2
                phi = np.column_stack((1-x, x))
                points = g.p0[:, None] + x[None, :, None]*g.segments[:, None]
                a, b = np.array([0, 11, 20]), np.array([41, 49, 57, 71])
                mask = np.ones((len(a), len(b)), bool)
                mask[0, 1] = False
                args = (k, points[a], points[b], w, phi, g.normals[a], g.normals[b], mask)
                expected = flux.smooth_numpy(*args)
                np.testing.assert_array_equal(expected[:, 0, 1], 0.)
                if not table.native_checked or far.flux_library() is None:
                    self.skipTest(f"Native flux kernel or validated native table unavailable for k={k}")
                for combined in (True, False):
                    flags = (True, True, combined, combined)
                    result = far.far_block(table, *args, *flags, direct_flux=True)
                    before = far.far_block(table, *args, *flags)
                    self.assertEqual(len(result), 4)
                    for u, v in zip(result[:3], before):
                        np.testing.assert_array_equal(u, v)
                    np.testing.assert_allclose(result[-1], expected, rtol=3.e-13, atol=3.e-15)

    def test_flag_preserves_weak_tiles_and_quadrature(self):
        # A single small tile hides changes in the cache-based tile size.
        mesh = loops(170)
        assemble = operators._assemble_linear_hypersingular_matrix

        def weak(enabled):
            with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX=enabled), \
                 patch.object(flux, 'selection', return_value=False) as select, \
                 patch.object(operators, '_graded_w_far_order',
                              wraps=operators._graded_w_far_order) as orders:
                result = assemble(mesh, 2.)
            return result, orders.call_args_list, select.call_count

        with execution_scope(dict(assembly_threads=1, blas_threads=1, assembly_tile=0)):
            baseline, orders, skipped = weak('0')
            trial, actual, selected = weak('1')
        self.assertEqual(skipped, 0)
        self.assertGreater(selected, 1)
        self.assertEqual(actual, orders)
        np.testing.assert_array_equal(trial, baseline)

    def test_attenuating_rejected_table_uses_scipy(self):
        # Rejection of both polynomial degrees can vary with the platform.
        # Exercise that path deterministically on a lossy, separated pair.
        mesh, k = loops(gap=3.), 1.3-.9j
        state = cpu.CPUState(kernel_only=True)
        with cpu._STATE.override(state), \
             patch.object(kernels, 'KernelTable', side_effect=kernels.Rejected('test fit')), \
             patch.object(flux, 'smooth_numpy', wraps=flux.smooth_numpy) as fallback:
            w = operators._assemble_linear_hypersingular_matrix(mesh, k)
        self.assertTrue(fallback.called)
        self.assertFalse(state.table_events[-1]['used'])
        for i, j in ((0, 40), (8, 51), (20, 60)):
            np.testing.assert_allclose(w[i, j], reference(mesh, i, j, k), rtol=2.e-12, atol=1.e-22)

    def test_legacy_library_fallback(self):
        m = loops()
        k = 1.2
        with patch.object(far, 'flux_library', return_value=None), \
             patch.object(flux, 'smooth_numpy', wraps=flux.smooth_numpy) as fallback:
            w = operators._assemble_linear_hypersingular_matrix(m, k)
        self.assertTrue(fallback.called)
        self.assertLess(abs(w[20, 40]-reference(m, 20, 40, k)), 2.e-17)
