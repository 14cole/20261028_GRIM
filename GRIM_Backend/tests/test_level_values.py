"""Check that percentiles take the right sample and that levels far from 0 dB survive a conversion."""
from fractions import Fraction
import math
import unittest

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.reduction_workspace import nearest_rank, rank_in_place
from GRIM_Backend.datasets.transforms import convert_extrusion, offset_db
from GRIM_Backend.plotting.modes import common
from GRIM_Backend.plotting.modes.sector_stats_mode import SectorCut, cut_statistics
from GRIM_Backend.plotting.sweep_analysis import options, reduce_phase, reduce_power

C0 = 299_792_458.0
UNITS = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}


class NearestRank(unittest.TestCase):
    def test_every_whole_percentile_of_many_counts(self):
        for count in (1, 2, 3, 7, 50, 100, 360, 361, 7200):
            for percentile in (*range(101), 2.5, 33.3, 99.9):
                rank = max(math.ceil(Fraction(str(percentile)) * count / 100), 1)
                self.assertEqual(int(nearest_rank(percentile, count)), rank - 1, (percentile, count))
        with self.assertRaises(ValueError):
            nearest_rank(100.5, 10)

    def test_statistics_and_plots_take_that_sample(self):
        field = np.random.default_rng(4).permutation(np.arange(1.0, 101.0)) * np.exp(1j * np.arange(100.0))
        grid = RcsGrid(np.arange(100.0), [0.0], [10.0], ["VV"], rcs=field[:, None, None, None], units=UNITS)
        cut = SectorCut("file", grid, np.asarray(grid.azimuths), np.arange(100), 0, np.arange(1), 0, (0.0, 99.0),
                        common.Sector(0.0, 99.0, 360.0), "box")
        for percentile in (7, 14, 28, 55, 56, 90):
            with self.subTest(percentile):
                power = float(percentile) ** 2
                statistics = grid.statistics_dataset(f"p{percentile}", axes=("azimuth",)).power
                self.assertAlmostEqual(float(statistics.ravel()[0]) / power, 1.0, places=6)
                self.assertAlmostEqual(cut_statistics(cut, percentile)["percentile"] / power, 1.0, places=6)
                self.assertEqual(rank_in_place(np.arange(1.0, 101.0), "percentile", percentile), percentile)
                config = options({"mode": "percentile", "percentile": percentile})
                value, _count = reduce_power(np.abs(field)[:, None] ** 2, config)
                self.assertAlmostEqual(float(np.ravel(value)[0]) / power, 1.0, places=6)
                angle, _count = reduce_phase(field[:, None], config)
                expected = np.degrees(np.angle(field[np.argsort(np.abs(field))[percentile - 1]]))
                self.assertAlmostEqual(float(angle[0]), expected, places=6)


class ExtremeLevels(unittest.TestCase):
    def grid(self, power, storage, quantity="sigma_3d"):
        power = np.full((1, 1, 1, 1), power, np.float32)
        samples = {"rcs_power": power} if storage == "power" else {
            "rcs": np.sqrt(power.astype(np.float64)).astype(np.complex64), "rcs_domain": "complex_amplitude"}
        return RcsGrid([0.0], [0.0], [10.0], ["VV"], units={**UNITS, "rcs_linear_quantity": quantity}, **samples)

    def test_an_extrusion_keeps_deep_and_high_returns(self):
        for storage in ("power", "complex"):
            for power, length in ((1e-40, 100.0), (1e35, 0.001), (1e-3, 2.0)):
                with self.subTest(storage, power=power):
                    source = self.grid(power, storage)
                    width = convert_extrusion(source, to="dbke", length_m=length)
                    expected = power * C0 / (2.0 * length ** 2 * 1e10)
                    self.assertAlmostEqual(float(width.power.item()) / expected, 1.0, places=4)
                    back = convert_extrusion(width, to="dbsm", length_m=length)
                    self.assertAlmostEqual(float(back.power.item()) / float(source.power.item()), 1.0, places=4)
        self.assertEqual(convert_extrusion(self.grid(1.0, "power"), to="dbke", length_m=2.0).power.dtype, np.float32)

    def test_a_large_offset(self):
        for storage in ("power", "complex"):
            for power, offset in ((1e-20, 400.0), (1e30, 120.0), (1e-30, -120.0), (1.0, 3.0), (0.0, 400.0)):
                with self.subTest(storage, power=power, offset=offset):
                    shifted = float(offset_db(self.grid(power, storage), offset).power.item())
                    expected = power * 10.0 ** (offset / 10.0)
                    self.assertAlmostEqual(shifted / expected if expected else 1.0 + shifted, 1.0, places=4)


if __name__ == "__main__":
    unittest.main()
