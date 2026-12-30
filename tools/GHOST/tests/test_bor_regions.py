"""Round bodies with any arrangement of coatings: the same body drawn in other ways, and coatings of air."""
import os
import sys
import unittest
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import numpy as np

from ghost_backend.bor import dispatch
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.geometry.validation import GeometryAudit

FREQUENCY = 6.
WAVE = .299792458/FREQUENCY
RAM, GLASS, AIR = '4 -0.4 1.5 -0.6', '3.2 -0.03 1 0', '1 0 1 0'
R, H, C = .4, .3, .04                           # the metal core and the thickness of its coating, in wavelengths
BACK = ('2 {n} 0 0 0', [(R, -H), (0, -H)])


def text(segments, materials, n=-8):
    out = 'title: body\n'
    for name, (properties, points) in enumerate(segments):
        points = np.array(points, float)*WAVE
        lines = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
        out += f'segment: s{name} {properties[0]}\nproperties: {properties.format(n=n)}\n{lines}'
    return out+'IBCS_Resistances:\nDielectrics:\n'+''.join(f'{flag} {m}\n' for flag, m in enumerate(materials, 1))


def fields(segments, materials=(RAM, GLASS, AIR), n=-8):
    found = solve_monostatic_rcs_bor(build_geometry_snapshot(*parse_geometry(text(segments, materials, n))), [FREQUENCY],
                                     [0., 40., 90., 180.], geometry_units='meters', workers=1)
    return np.array([[row['rcs_amp_real']+1j*row['rcs_amp_imag'] for row in found['co_solved_samples'][p]] for p in ('VV', 'HH')])


def coat(flag, inner, outer, height=C):
    """A coating of its own on the top face between two radii: its surface and the metal under it."""
    top = [(inner, H), (inner, H+height), (outer, H+height), (outer, H)] if inner else [(0, H+height), (outer, H+height), (outer, H)]
    return [(f'3 {{n}} 0 {flag} 0', top), (f'4 {{n}} 0 {flag} 0', [(inner, H), (outer, H)])]


def bare(*radii):
    return [('2 {n} 0 0 0', [(a, H), (b, H)]) for a, b in zip(radii[::2], radii[1::2])]


SIDE = ('2 {n} 0 0 0', [(R, H), (R, -H)])


class Regions(unittest.TestCase):
    def same(self, first, second, limit):
        error = abs(first-second).max()/abs(second).max()
        self.assertLess(error, limit)
        return error

    def test_separate_coatings_of_air_change_nothing(self):
        body = fields([*bare(0, R), SIDE, BACK])
        for flags in ((3, 3), (3, 4)):              # one material twice, or two materials
            with self.subTest(flags=flags):
                coated = fields([*coat(flags[0], 0, .15), *bare(.15, .25), *coat(flags[1], .25, .35), *bare(.35, R), SIDE, BACK],
                                (RAM, GLASS, AIR, AIR))
                self.same(coated, body, .01)

    def test_the_hollow_inside_of_a_partly_coated_core_does_not_resonate(self):
        """Close to a resonance of the inside, the electric equation alone amplified the mesh's error."""
        def can(radius, *coats):
            ends = [0, *(x for _, *ends in coats for x in ends), radius]
            segments = [segment for coating in coats for segment in coat(*coating, .03)]
            segments += [('2 {n} 0 0 0', [(a, H), (b, H)]) for a, b in zip(ends[::2], ends[1::2]) if b > a]
            segments += [('2 {n} 0 0 0', [(radius, H), (radius, H-.2)]), ('2 {n} 0 0 0', [(radius, H-.2), (0, H-.2)])]
            found = solve_monostatic_rcs_bor(build_geometry_snapshot(*parse_geometry(text(segments, (AIR, AIR), -10))),
                                             [FREQUENCY], [0., 40., 90.], geometry_units='meters', workers=1)
            return np.array([[row['rcs_amp_real']+1j*row['rcs_amp_imag'] for row in found['co_solved_samples'][p]]
                             for p in ('VV', 'HH')])
        for size, rings in ((3.8547, 0), (3.8317, 1)):              # their errors were .0085 and .0022
            with self.subTest(size=size, rings=rings):
                radius = size/(2*np.pi)
                middle = (.08+radius)/2
                self.same(can(radius, (1, 0, .08), *[(2, middle, middle+.04)][:rings]), can(radius), .0008)

    def test_a_second_coating_of_the_same_material_is_one_thicker_coating(self):
        one = fields([*coat(1, 0, R, 2*C), SIDE, BACK])
        two = [('3 {n} 0 4 0', [(0, H+2*C), (R, H+2*C), (R, H+C)]), ('5 {n} 0 4 1', [(0, H+C), (R, H+C)]),
               ('3 {n} 0 1 0', [(R, H+C), (R, H)]), ('4 {n} 0 1 0', [(0, H), (R, H)]), SIDE, BACK]
        self.same(fields(two, (RAM, GLASS, AIR, RAM)), one, .01)
        paint = fields(two, (RAM, GLASS, AIR, GLASS))
        self.assertGreater(abs(paint-one).max()/abs(one).max(), .05)

    def pocket(self, flag, inner=0):
        """A groove in the metal under the coating: open (air as air) or filled with a material."""
        a, b, d = .2, .24, .08
        wall = [(a, H), (a, H-d), (b, H-d), (b, H)]
        lid = ('5 {n} 0 1 %d' % flag, [(a, H), (b, H)]) if flag else ('3 {n} 0 1 0', [(b, H), (a, H)])
        head = [('4 {n} 0 1 0', [(0, H), (a, H)])] if not inner else bare(0, inner)
        coating = [(0, H+C), (R, H+C), (R, H)] if not inner else [(inner, H), (inner, H+C), (R, H+C), (R, H)]
        under = [('4 {n} 0 1 0', [(inner, H), (a, H)])] if inner and inner < a else []
        return [*head, *under, ('3 {n} 0 1 0', coating), ('%d {n} 0 %d 0' % (4 if flag else 2, flag), wall), lid,
                ('4 {n} 0 1 0', [(b, H), (R, H)]), SIDE, BACK]

    def test_an_air_pocket_under_a_coating(self):
        for inner in (0, .1, .2):                   # .2: the coating ends at the wall of the pocket
            with self.subTest(inner=inner):
                self.same(fields(self.pocket(0, inner)), fields(self.pocket(3, inner)), .01)
        filled = [('4 {n} 0 1 0', [(0, H), (.2, H), (.2, H-.08), (.24, H-.08), (.24, H), (R, H)]),
                  ('3 {n} 0 1 0', [(0, H+C), (R, H+C), (R, H)]), SIDE, BACK]
        self.same(fields(self.pocket(4), (RAM, GLASS, AIR, RAM)), fields(filled), .01)

    def test_a_segment_that_passes_a_junction_is_named(self):
        metal = ('2 {n} 0 0 0', [(.1, H), (.2, H), (.2, H-.08), (.24, H-.08), (.24, H)])
        with self.assertRaisesRegex(ValueError, "Segment 's2' continues past a point where other boundaries meet it"):
            fields([*coat(1, 0, .1), metal, ('3 {n} 0 1 0', [(.24, H), (.2, H)]),
                    ('3 {n} 0 1 0', [(.2, H), (.2, H+C), (R, H+C), (R, H)]), ('4 {n} 0 1 0', [(.24, H), (R, H)]), SIDE, BACK])

    def test_validate_accepts_an_air_pocket(self):
        segments, *rest = parse_geometry(text(self.pocket(0), (RAM, GLASS, AIR)))[1:]
        findings, _ = GeometryAudit(segments, *rest, '.', mode='bor').run()
        self.assertEqual([finding for finding in findings if finding[0] == 'ERROR'], [])


class ThinGaps(unittest.TestCase):
    def test_panels_much_shorter_than_a_thin_gap(self):
        """A groove filled with air drawn as two materials, one of them a layer 1/180 of its radius thick on the wall.

        With 12 panels on each side of the layer, their distance is several panels and yet tiny beside their radius.
        """
        a, b, c, d = .36, .362, .39, .01
        groove = [('2 {n} 0 0 0', [(0, H), (a, H), (a, H-d), (b, H-d), (c, H-d), (c, H), (R, H)]), SIDE, BACK]
        body = fields(groove)
        for panels in (1, 12):
            with self.subTest(panels=panels):
                layers = [*bare(0, a, c, R), (f'4 {panels} 0 3 0', [(a, H), (a, H-d), (b, H-d)]),
                          (f'5 {panels} 0 3 4', [(b, H-d), (b, H)]), ('4 {n} 0 4 0', [(b, H-d), (c, H-d), (c, H)]),
                          (f'3 {panels} 0 3 0', [(a, H), (b, H)]), ('3 {n} 0 4 0', [(b, H), (c, H)]), SIDE, BACK]
                found = fields(layers, (RAM, GLASS, AIR, AIR))
                self.assertLess(abs(found-body).max()/abs(body).max(), .01)


class Mesh(unittest.TestCase):
    def test_a_filled_ring_leaves_the_other_sides_as_they_are(self):
        """Each side is meshed for the media next to it, so that errors cancel in a difference with and without the ring."""
        top, bottom = [(0, H), (R, H), (R, .02)], [(R, -.02), (R, -H), (0, -H)]
        clean = [('2 0 0 0 0', top), ('2 0 0 0 0', [(R, .02), (R, -.02)]), ('2 0 0 0 0', bottom)]
        ring = [('2 0 0 0 0', top), ('3 0 0 2 0', [(R, .02), (R, -.02)]), ('4 0 0 2 0', [(R, .02), (R-.05, .02), (R-.05, -.02), (R, -.02)]),
                ('2 0 0 0 0', bottom)]

        def panels(segments):
            snapshot = build_geometry_snapshot(*parse_geometry(text(segments, (RAM, '9 -0.1 1 0', AIR))))
            _, _, materials, scale = dispatch.prepare_geometry(snapshot, '.', 'meters', mode='bor')
            chains = dispatch._chains_from_snapshot(snapshot, scale)
            dispatch._configure_segment_mesh(chains, snapshot, materials, [FREQUENCY])
            return [dispatch._run_element_count([chain], 1.) for chain in chains]

        plain, filled = panels(clean), panels(ring)
        self.assertEqual((plain[0], plain[2]), (filled[0], filled[3]))
        self.assertGreater(filled[1], 2*plain[1])


if __name__ == '__main__':
    unittest.main()
