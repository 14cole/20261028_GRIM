"""Body meshes in Assembly: a wing that is already in the mesh."""
import numpy as np

from tests import test_assembly_features as shared
from tests.test_assembly_features import amplitude, box, load, write_stl


def slab(x0, x1, chord, thick, sweep=0.0):
    """A closed wing panel of constant chord between two spanwise positions."""
    unit = box((1.0, 1.0, 1.0))
    x = x0 + (x1 - x0) * (unit[..., 0] + 0.5)
    return np.stack([x, unit[..., 1] * chord - sweep * (x - x0), unit[..., 2] * thick], axis=-1)


def level(field):
    return 10.0 * np.log10(4.0 * np.pi * np.mean(np.abs(field) ** 2) + 1e-30)


class WingInMesh(shared.BuildFiles):
    """A wing part on a body whose surface mesh already shows that wing."""

    def setUp(self):
        super().setUp()
        self.base = self.body("body.grim", np.arange(0.0, 360.0, 15.0), (-20.0, 5.0, 40.0))
        self.main = dict(root=(0.2, 0.0, 0.0), tip=(0.6, 0.0, 0.0))

    def built(self, name, *panels, wing=None, **options):
        write_stl(self.dir / f"{name}.stl", np.concatenate([box(), *panels]))
        plan = self.plan(self.base, f"{name}.grim", surface_mesh=str(self.dir / f"{name}.stl"),
                         wings=[wing or self.wing(**self.main)], line_locations_csv=None,
                         line_datasets={}, **options)
        return amplitude(self.features(plan))[..., :2], " ".join(plan.validation_warnings), plan

    def test_its_own_surface_does_not_hide_it(self):
        truth, said, plan = self.built("without")
        self.assertNotIn("already in the body mesh", said)
        cases = {
            "as_drawn": (slab(0.2, 0.6, 0.12, 0.016), {}),
            "thicker": (slab(0.2, 0.6, 0.145, 0.020), {}),
            "longer": (slab(0.2, 0.64, 0.12, 0.016), {}),
            "root_inside": (slab(0.2, 0.6, 0.12, 0.016), dict(root=(0.0, 0.0, 0.0))),
        }
        for name, (panel, changed) in cases.items():
            with self.subTest(name):
                found, said, plan = self.built(
                    name, panel, wing=self.wing(**{**self.main, **changed}))
                self.assertIn("Wing 'main' is already in the body mesh. Its own surface there "
                              "does not hide it.", said)
                self.assertIn("counts twice: untick Use", said)
                self.assertAlmostEqual(level(found), level(truth), delta=1.0)
        swept = self.wing(root=(0.2, 0.0, 0.0), tip=(0.6, -0.28, 0.0))
        self.assertAlmostEqual(
            level(self.built("swept", slab(0.2, 0.6, 0.12, 0.016, 0.7), wing=swept)[0]),
            level(self.built("swept_without", wing=swept)[0]), delta=1.0)

    def test_what_is_said_about_the_mesh(self):
        _field, said, _plan = self.built("wide", slab(0.2, 0.6, 0.24, 0.016))
        self.assertIn("larger than wing 'main' or sits elsewhere", said)
        _field, said, _plan = self.built("off", slab(0.2, 0.6, 0.12, 0.016), shadow=False)
        self.assertIn("already in the body mesh. If the body response", said)
        self.assertNotIn("does not hide it", said)
        # A canard that starts at the centre line is no copy of the body around it.
        canard = self.wing(root=(0.0, 0.0, 0.0), tip=(0.36, 0.0, 0.0))
        _field, said, plan = self.built("canard", wing=canard)
        self.assertNotIn("already in the body mesh", said)
        self.assertRegex(said, r"5\d% of wing 'main' lies inside the body and adds nothing")
        # The other wing, on the far side, does not count as this one.
        _field, said, _plan = self.built("other_side", slab(-0.6, -0.2, 0.12, 0.016))
        self.assertNotIn("already in the body mesh", said)
