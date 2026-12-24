"""Panels toward corners, open ends and junctions: the ratio, its floor and what must keep halving."""
import math
import unittest

import numpy as np

from ghost_backend.bor import dispatch as bor
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import geometry
from ghost_backend.twod.adaptive_geometry import panel_parameters, protected_vertices
from ghost_backend.twod.preparation import prepare_geometry
from ghost_backend.twod.solver import segment_wavelengths

GLASS = '1 3 0 1 0'


def snapshot(rows, dielectrics='', ibcs=''):
    """Segments of (properties, points), points in metres."""
    text = 'Title: corner grading\n'
    for i, (properties, points) in enumerate(rows):
        text += 'Segment: s{} {}\nproperties: {}\n'.format(i, properties.split()[0], properties)
        text += ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(text+'IBCS:\n'+ibcs+'\nDielectrics:\n'+dielectrics+'\n'))


def loop(width, height):
    x, y = width/2, height/2
    return [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)]


def panels(snap, frequency=1., grading=True, **settings):
    snap = dict(snap, **settings)
    with execution_scope(dict(mesh_grading=grading, mesh_strategy='local' if '_2d_hp_coarsening' in snap else 'global')):
        _, _, materials, scale = prepare_geometry(snap, None, 'meters')
        wavelength = geometry._mesh_wavelength_for_snapshot(snap, materials, frequency)[0]
        return geometry._build_panels(
            snap, scale, wavelength, materials=materials, frequencies_ghz=[frequency],
            segment_wavelengths=segment_wavelengths(snap, materials, [frequency], scale, wavelength))


def lengths(mesh, a, b):
    """Panel lengths of the primitive from a to b, in drawing order."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = (b-a)/np.linalg.norm(b-a)
    on = [p for p in mesh if abs(np.cross(np.append(along, 0), np.append(p.center-a, 0))[2]) < 1e-9
          and 0 < (p.center-a) @ along < np.linalg.norm(b-a)]
    return np.array([p.length for p in sorted(on, key=lambda p: (p.center-a) @ along)])


class CornerGradingTests(unittest.TestCase):
    def test_a_corner_takes_the_same_panels_and_each_is_a_fifth_of_the_next(self):
        square = snapshot([('2 -20 0 0 0', loop(.8, .8))])
        plain, graded = panels(square, grading=False), panels(square)
        self.assertLess(np.ptp([p.length for p in plain]), 1e-12)
        side = lengths(graded, (-.4, .4), (.4, .4))
        levels = geometry._sharp_grading_levels(2/3, .8/54, .8/54, geometry.C0/1e9)
        self.assertEqual(len(graded), len(plain)+8*levels)
        np.testing.assert_allclose(side, side[::-1], rtol=1e-9)
        end = plain[0].length*np.array([.2**levels]+[.8*.2**k for k in range(levels-1, -1, -1)])
        np.testing.assert_allclose(side[:levels+1], end, rtol=1e-9)
        np.testing.assert_allclose(side[levels+1:-levels-1], plain[0].length, rtol=1e-9)

    def test_the_smallest_panel_is_limited_in_steps_of_the_ratio(self):
        for nu in (.05, .2, .5, .7):
            for end in (1e-6, 3e-5, .015):
                halves = geometry._sharp_grading_levels(nu, end, end, .3)
                fifths = geometry._sharp_grading_levels(nu, end, end, .3, ratio=.2)
                self.assertLessEqual(fifths, halves)
                self.assertGreaterEqual(end*.2**fifths, geometry.SHARP_GRADING_MIN_PANEL_M*(1-1e-9))
                self.assertTrue(fifths == halves or end*.2**(fifths+1) < geometry.SHARP_GRADING_MIN_PANEL_M)
        self.assertEqual(geometry._junction_grading_levels(.015, .3), geometry.JUNCTION_GRADING_LEVELS)
        self.assertEqual(geometry._junction_grading_levels(1.1e-7*5, .3), 1)

    def test_bodies_of_revolution_keep_halving(self):
        # The BoR mesher calls the same function without a ratio. Values from
        # before the planar ratio changed, with the floor counted in halvings.
        self.assertEqual(bor.BOR_JUNCTION_GRADING_RATIO, .5)
        cases = ((.5, .015, .015, 4), (.05, .015, .015, 17), (2/3, .015, .015, 2), (.5, .001, .015, 1),
                 (.5, .001, .001, 8), (.3, 2e-6, 2e-6, 4), (.85, .015, .015, 1))
        for nu, end, scale, expected in cases:
            self.assertEqual(geometry._sharp_grading_levels(nu, end, scale, .3), expected, (nu, end, scale))

    def test_a_sheet_on_a_dielectric_keeps_halving(self):
        a, b = (0, .1), (.5, .1)
        bridge = snapshot([('1 -20 1 0 0', [a, b]),
                           ('3 -20 0 1 0', [(0, 0), (-.2, 0), (-.2, .2), (0, .2), (0, .1), (0, 0)]),
                           ('3 -20 0 1 0', [(.5, 0), (.5, .1), (.5, .2), (.7, .2), (.7, 0), (.5, 0)])],
                          '1 40 0 1 0', '1 constant 100 0 100 0')
        fine = lengths(panels(bridge), a, b)
        self.assertLess(fine[0], 1e-6)                                      # the sensitive contact's own floor
        np.testing.assert_allclose(fine[1:10]/fine[0], 2.**np.arange(9), rtol=1e-5)
        coarse = lengths(panels(bridge, _2d_sheet_contact_coarsening=3), a, b)
        self.assertEqual(len(coarse), len(fine)-6)
        self.assertAlmostEqual(coarse[0]/fine[0], 8, 6)
        # The free corners of the same blocks shrink by the new ratio.
        top = lengths(panels(bridge), (0, .2), (-.2, .2))
        self.assertAlmostEqual((top[0]+top[1])/top[0], 5, 6)

    def test_automatic_elements_take_one_more_level(self):
        square = snapshot([('2 -20 0 0 0', loop(3., 3.))])
        settings = dict(_2d_hp_coarsening=8., _2d_hp_refinements={})
        side = lengths(panels(square, **settings), (-1.5, 1.5), (1.5, 1.5))
        element = 3/math.ceil(200.2/8)
        levels = geometry._sharp_grading_levels(2/3, element, element, geometry.C0/1e9)+1
        np.testing.assert_allclose(side[levels+1:-levels-1], element, rtol=1e-9)
        np.testing.assert_allclose(side[0], element*.2**levels, rtol=1e-6)
        self.assertEqual(len(side), 26+2*levels)
        np.testing.assert_allclose([p.length for p in panels(square, grading=False, **settings)], element, rtol=1e-9)

    def test_automatic_elements_still_stretch_where_the_corner_rule_does_nothing(self):
        # The end of a 5 mm dielectric plate looks regular from elements of
        # 17 mm. Without the stretching its certified error rose from 1e-5 to 2e-4.
        plate = snapshot([('3 -20 0 1 0', loop(.6, .005))], GLASS)
        settings = dict(_2d_hp_coarsening=8., _2d_hp_refinements={})
        top = lengths(panels(plate, 4., **settings), (-.3, .0025), (.3, .0025))
        self.assertLess(top[0], top[len(top)//2]/5)
        # Slight outward bends are not graded either, and keep the stretching.
        t = np.pi-2*np.pi*np.arange(19)/18
        polygon = snapshot([('2 -20 0 0 0', [tuple(p) for p in .6*np.column_stack((np.cos(t), np.sin(t)))])])
        bends = np.array([p.length for p in panels(polygon, 6., **settings)]).reshape(18, -1)
        self.assertGreater(bends.shape[1], 2)
        self.assertLess(bends[:, 0].max(), .8*bends.max())
        # A graded corner is not stretched as well, and nor is a conductor's inner
        # corner, where the field is smooth.
        self.assertEqual(len(protected_vertices(plate, 1., lambda point: False)), 4)
        self.assertEqual(len(protected_vertices(plate, 1., lambda point: point[0] < 0)), 2)
        ell = snapshot([('2 -20 0 0 0', [(0, 0), (0, 4), (2, 4), (2, 2), (4, 2), (4, 0), (0, 0)])])
        inner = lengths(panels(ell, **settings), (2, 4), (2, 2))
        self.assertAlmostEqual(inner[0]/inner[-1], .2**3, 6)
        self.assertAlmostEqual(inner[-1]/inner[-2], 1, 6)
        # A sheet on a dielectric keeps its stretching and takes no levels.
        a, b = np.array([0, 1.]), np.array([4., 1.])
        bridge = snapshot([('1 -20 1 0 0', [a, b]),
                           ('3 -20 0 1 0', [(0, 0), (-1, 0), (-1, 2), (0, 2), (0, 1), (0, 0)]),
                           ('3 -20 0 1 0', [(4, 0), (4, 1), (4, 2), (5, 2), (5, 0), (4, 0)])], GLASS, '1 constant 100 0 100 0')
        sheet = lengths(panels(bridge, **settings), a, b)
        np.testing.assert_allclose(sheet[:4]/sheet[0], (1, 3, 5, 7), rtol=.02)      # the start of 1-cos(t)


if __name__ == '__main__':
    unittest.main()
