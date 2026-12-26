"""Run-summary text must agree with the Results panel and avoid false precision."""
import os
import unittest
from types import SimpleNamespace

from ibc.compute import INCH_TO_M, ConstantMaterial, LoadedLayer, compute_angle_metrics_many, make_frequency_sweep
from ibc.analysis_data import band_metrics

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from ibc.ui import ImpedanceGui
except ImportError:
    ImpedanceGui = None

FREQUENCIES = make_frequency_sweep(2, 18, 1)
LAYERS = [LoadedLayer(0.07 * INCH_TO_M, False, 0.0, ConstantMaterial(6 - 1.5j, 1.4 - 0.6j), None)]


@unittest.skipIf(ImpedanceGui is None, 'PySide6 is not installed')
class Summaries(unittest.TestCase):
    def setUp(self):
        self.gui = SimpleNamespace(_stats=lambda values: ImpedanceGui._stats(None, values),
                                   _widest_band=ImpedanceGui._widest_band)
        self.metrics = compute_angle_metrics_many(FREQUENCIES, 0.0, LAYERS, 'te')
        grid = {key: [[value] for value in values] for key, values in self.metrics.items()}
        self.grid = dict(grid, freq_ghz=FREQUENCIES, angle_deg=[0.0], thickness_in=[0.07])
        self.widest = band_metrics(FREQUENCIES, grid['metal_loss_db'], -10.0)[0].widest_ghz
        self.assertGreater(self.widest, 1.0)
        self.assertNotEqual(self.widest, round(self.widest))  # interpolated, not a whole step

    def test_bandwidth_matches_the_results_panel(self):
        texts = (ImpedanceGui._summarize_frequency_run(self.gui, FREQUENCIES, LAYERS, 'te', False, 'pec'),
                 ImpedanceGui._summarize_angle_run(self.gui, self.grid, 'te', False),
                 ImpedanceGui._summarize_thickness_run(self.gui, self.grid, 'te', 0.0, False))
        for text in texts:
            self.assertIn(f'{self.widest:.3f} GHz', text)

    def test_wrapped_phase_is_not_averaged(self):
        text = ImpedanceGui._summarize_frequency_run(self.gui, FREQUENCIES, LAYERS, 'te', False, 'pec')
        self.assertNotIn('phase deg mean', text)
        phase = self.metrics['metal_phase_deg']
        self.assertIn(f'2 / 18 GHz: {phase[0]:.1f} / {phase[-1]:.1f} deg', text)
        self.assertNotIn('phase', ImpedanceGui._summarize_angle_run(self.gui, self.grid, 'te', False))


if __name__ == '__main__':
    unittest.main()
