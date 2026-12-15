"""Regression checks for geometry reuse and bounded H-matrix products."""
from types import SimpleNamespace
import unittest

import numpy as np

from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
from ghost_backend.compressed.hmatrix import HMatrixOperator


def mesh_of(connections, n):
    elements = []
    for j, nodes in enumerate(connections):
        # The endpoint of the first segment cannot be recovered exactly
        # by subtracting and adding the start coordinate.
        p0 = np.array([float(j + 1), 0.])
        p1 = np.array([1.e-18, float(j + 1)])
        elements.append(SimpleNamespace(node_ids=nodes, panel_index=j//2,
            p0=p0, p1=p1, normal=np.array([0., 1.]), center=(p0+p1)/2,
            length=np.linalg.norm(p1-p0)))
    return SimpleNamespace(elements=elements, nodes=list(range(n)))


class GeometryWorkspace(unittest.TestCase):
    def test_geometry_preserves_stored_endpoint_and_panel_ids(self):
        mesh = mesh_of([(0, 1), (1, 2), (2, 3)], 4)
        plan = AssemblyGeometry(mesh)
        self.assertNotEqual((plan.p0 + plan.segments)[0, 0], mesh.elements[0].p1[0])
        np.testing.assert_array_equal(plan.p1, [e.p1 for e in mesh.elements])
        np.testing.assert_array_equal(plan.panel_index, [0, 0, 1])
        self.assertFalse(plan.p1.flags.writeable)
        self.assertFalse(plan.panel_index.flags.writeable)
        with self.assertRaises(ValueError):
            plan.validate(mesh_of([(1, 0), (2, 1), (3, 2)], 4))

    def test_node_ids_cannot_wrap_in_either_incidence_layout(self):
        edges = [(0, 1), (1, 2)]
        # The isolated fourth node selects the variable-width lookup.
        for count in (3, 4):
            plan = AssemblyGeometry(mesh_of(edges, count))
            for bad in ([-1], [1, -count], np.array([0, -1, 2])[::-1], [count]):
                with self.subTest(count=count, ids=bad), self.assertRaises(IndexError):
                    plan.elements_touching([], [0], bad)
            np.testing.assert_array_equal(plan.elements_touching([2]), [False, True])

    def test_noninteger_node_ids_cannot_be_coerced(self):
        for count in (3, 4):
            plan = AssemblyGeometry(mesh_of([(0, 1), (1, 2)], count))
            for bad in ([-.5], [0, 1.25], [1.], [1, True], [np.bool_(False)],
                        ['1'], [1+0j], [None], [2**72], np.array([2**64-1], np.uint64),
                        np.array([np.nan]), np.array([np.inf]), np.array([True]),
                        np.array([1, .5], object), np.array([1.]), np.array([[1]])):
                with self.subTest(count=count, ids=bad), self.assertRaises(IndexError):
                    plan.elements_touching([], [2], bad)
            for good in ([np.int32(0), np.uint64(2)], np.array([2, 0], object),
                         np.arange(3, dtype=np.uint8)[::-2], range(0, 3, 2)):
                np.testing.assert_array_equal(plan.elements_touching(good), [True, True])
            np.testing.assert_array_equal(plan.elements_touching([], np.empty(0)), [False, False])

    def test_masked_and_empty_multidimensional_ids_are_rejected(self):
        for count in (3, 4):
            plan = AssemblyGeometry(mesh_of([(0, 1), (1, 2)], count))
            for bad in (np.ma.array([0, 2], mask=[False, True]),
                        np.ma.array([0, 2], dtype=object, mask=[False, True]),
                        np.ma.array([1], mask=False), np.ma.masked,
                        np.empty((0, 2), int), np.empty((1, 0))):
                with self.subTest(count=count, ids=bad), self.assertRaises(IndexError):
                    plan.elements_touching([0], bad)
            np.testing.assert_array_equal(plan.elements_touching(np.empty(0)), [False, False])
            np.testing.assert_array_equal(plan.elements_touching([0]), [True, False])

    def test_narrow_ids_widen_before_variable_width_lookup(self):
        plan = AssemblyGeometry(mesh_of([(0, 1), (1, 255)], 256))
        np.testing.assert_array_equal(plan.elements_touching(np.array([255], np.uint8)),
                                      [False, True])

    def test_query_covers_isolated_nodes_branches_and_higher_order(self):
        for edges,n in [([], 0), ([], 2), ([(0, 1), (1, 2), (2, 0)], 4),
                        ([(0, 1, 3), (1, 2, 4), (2, 0, 5)], 6),
                        ([(1, 0, 3, 4), (2, 0, 5, 6)], 7)] + [
                          ([(k, 0) for k in range(1, d+1)], d+1) for d in range(1, 9)]:
            with self.subTest(edges=edges):
                plan = AssemblyGeometry(mesh_of(edges, n))
                for ids in [[], list(range(n)), list(range(n))[::-2]] + [[i, i] for i in range(n)]:
                    expected = [bool(set(nodes).intersection(ids)) for nodes in edges]
                    actual = plan.elements_touching(ids[::2], [], ids[1::2])
                    np.testing.assert_array_equal(actual, expected)


class Products(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(2091)
        n = 377
        x = np.linspace(0, 1, n)[rng.permutation(n)]
        xy = np.column_stack([x, .2*np.sin(x)])
        cls.matrix = np.exp((1.1+3j)*x[:, None]*x[None, :]) + np.diag(3 + x)
        def fetch(rows, columns):
            raw = cls.matrix[np.ix_(rows, columns)]
            return raw, np.zeros(raw.shape)
        cls.op = HMatrixOperator(SimpleNamespace(n=n, get_with_error=fetch), xy, leaf=32)
        cls.x = rng.normal(size=(n, 96)) + 1j*rng.normal(size=(n, 96))

    def test_unpermuted_rhs_matches_position_products(self):
        op = self.op
        self.assertTrue(op.far)
        for x in (self.x.copy(), self.x[:, :1].copy(), self.x[:, ::2],
                  np.asfortranarray(self.x), self.x.real, self.x.astype(np.complex64)):
            x.flags.writeable = False
            before = x.copy()
            for trans in (0, 1, 2):
                expected = np.empty(x.shape, complex)
                expected[op.order] = op.matmul_positions(
                    np.ascontiguousarray(x[op.order], dtype=complex), trans)
                result = op.matmul(x, trans)
                np.testing.assert_array_equal(result, expected)
                self.assertFalse(np.shares_memory(x, result))
                np.testing.assert_array_equal(x, before)

    def test_wide_vector_and_invalid_products(self):
        op = self.op
        for x in (self.x[:, 0].copy(), np.tile(self.x, (1,3))):
            np.testing.assert_allclose(op @ x, self.matrix @ x, rtol=1e-10, atol=1e-10)
        for bad in (self.x[:-1], self.x[:, :0], self.x * np.nan):
            with self.assertRaises(ValueError):
                op.matmul(bad)
