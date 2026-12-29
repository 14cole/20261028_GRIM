"""The search for recipes: narrow limits, small amounts and repeated results."""
import math
import os
import random
import unittest

from ibc import compute, design_search
from ibc.compute import MaterialTable, MixCandidate, UncertaintyConfig, validate_fraction_bounds
from ibc.design_search import MixSearchRequest, run_mix_search
from ibc.ui_options import MIX_PERFORMANCE_SPEC_BY_LABEL, MIX_SCORE_MODE_OPTIONS

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication
    from ibc import ui
except ImportError:
    ui = None

EPS0 = 8.8541878128e-12
FIBER = dict(shape='fiber', aspect=300.0, orientation='random')


def search(freqs, thickness, materials, limits, seed, **shapes):
    """Recipes for the lowest reflection at normal incidence, and how many were tried."""
    tables = {name: MaterialTable(list(freqs), [complex(eps(f) if callable(eps) else eps) for f in freqs],
                                  [complex(mu)] * len(freqs)) for name, (eps, mu) in materials.items()}
    request = MixSearchRequest(
        uncertainty_cfg=UncertaintyConfig(False, 0, 0, 0),
        comp_snapshot=[dict(file=name, parts=1.0, density=0.0, **shapes.get(name, {})) for name in materials],
        target_freqs=list(freqs), rule_norm='maxwell-garnett', property_mode=False, performance_mode=True, target=None,
        thickness_in=thickness, score_mode=MIX_SCORE_MODE_OPTIONS[0], search_seed=seed,
        performance_config={**next(iter(MIX_PERFORMANCE_SPEC_BY_LABEL.values())), 'target': -10.0, 'angles': [0.0], 'wave_pol': 'te'},
        lower=[low / 100 for low, _high in limits], upper=[high / 100 for _low, high in limits],
        max_evals=400, top_n=10, refine=True)
    tried = []
    candidates, plots, _message = run_mix_search(
        request, read_table=lambda path: tables[str(path)],
        progress=lambda done, _total, phase: tried.append(done) if phase == 'Sampling' else None)
    assert len(plots) == len(candidates)
    return candidates, tried[-1]


class RecipeSearch(unittest.TestCase):
    def test_a_small_range_is_searched_in_full(self):
        """0.03 % of long conducting fibers is best; more of them reflect like metal."""
        freqs = [11.75 + 0.05 * i for i in range(11)]
        materials = dict(epoxy=(2.9 - 0.03j, 1), fiber=(lambda f: 1 - 60000j / (2 * math.pi * f * 1e9 * EPS0), 1))
        for highest in (1, 0.3):
            for seed in (12, 14, 16, 18):
                with self.subTest(highest=highest, seed=seed):
                    candidates, tried = search(freqs, 0.1, materials, [(0, 100), (0, highest)], seed, fiber=FIBER)
                    self.assertEqual(tried, 400)
                    self.assertAlmostEqual(candidates[0].score_db - 10, -14.42, delta=0.01)
                    self.assertAlmostEqual(100 * candidates[0].fractions[1], 0.0317, delta=0.0002)

    def test_a_sharp_best_recipe_is_found_among_all_shares(self):
        """Random recipes stopped at 0.37 % and -2.8 dB for some seeds. Two ingredients need no luck."""
        freqs = [11.75 + 0.05 * i for i in range(11)]
        materials = dict(epoxy=(2.9 - 0.03j, 1), fiber=(lambda f: 1 - 60000j / (2 * math.pi * f * 1e9 * EPS0), 1))
        found = []
        for seed in (2, 5, 14, 19, 23):
            with self.subTest(seed=seed):
                candidates, tried = search(freqs, 0.1, materials, [(0, 100), (0, 100)], seed, fiber=FIBER)
                self.assertEqual(tried, 400)
                self.assertAlmostEqual(candidates[0].score_db - 10, -14.424, delta=0.001)
                found.append([c.fractions for c in candidates])
        self.assertEqual(found, found[:1]*5)

    def test_every_recipe_is_listed_once(self):
        materials = dict(epoxy=(2.9 - 0.03j, 1), filler=(12 - 0.6j, 3 - 2.5j), carbon=(40 - 30j, 1))
        freqs = [8 + 0.25 * i for i in range(17)]
        for seed in (1, 2, 3):
            candidates, _tried = search(freqs, 0.12, materials, [(40, 100), (0, 50), (0, 20)], seed)
            shown = [tuple(compute.recipe_percents(c.fractions)) for c in candidates]
            self.assertEqual(shown[0], ('50', '50', '0'))
            self.assertEqual(len(set(shown)), len(shown))
            self.assertEqual(candidates, sorted(candidates, key=lambda c: c.score_db))

    def test_draws_stay_inside_their_limits_and_fill_them(self):
        rng = random.Random(1)
        for lower, upper in (([0, 0], [1, 0.01]), ([0.4, 0, 0], [1, 0.5, 0.2]), ([0.2, 0.1, 0, 0.3], [0.5, 0.4, 0.001, 0.6]),
                             ([0, 0.25, 0], [0.5, 0.25, 0.5])):
            validate_fraction_bounds(lower, upper)
            draws = [design_search.draw_recipe(rng, lower, upper) for _ in range(500)]
            for i, (low, high) in enumerate(zip(lower, upper)):
                amounts = [draw[i] for draw in draws]
                # What the others leave can be less than the entered range.
                low = max(low, 1 - sum(upper) + upper[i])
                high = min(high, 1 - sum(lower) + lower[i])
                self.assertGreaterEqual(min(amounts), low - 1e-12)
                self.assertLessEqual(max(amounts), high + 1e-12)
                self.assertGreaterEqual(max(amounts) - min(amounts), 0.9 * (high - low))
            self.assertLess(max(abs(sum(draw) - 1) for draw in draws), 1e-12)


class ReadableAmounts(unittest.TestCase):
    def test_three_digits_of_the_smallest_amount(self):
        for fractions, shown in (((0.999683, 0.000317), '99.9683 0.0317'), ((0.99995, 0.00005), '99.995 0.005'),
                                 ((0.5, 0.5, 0), '50 50 0'), ((1 / 3, 2 / 3), '33.3 66.7'), ((1, 0), '100 0'),
                                 ((0.502592, 0.497408, 3e-9), '50.3 49.7 0'), ((0, 0), '0 0')):
            self.assertEqual(' '.join(compute.recipe_percents(fractions)), shown)

    @unittest.skipIf(ui is None, 'PySide6 is not installed')
    def test_the_page_shows_them(self):
        app = QApplication.instance() or QApplication([])
        gui = ui.ImpedanceGui()
        self.addCleanup(app.processEvents)
        self.addCleanup(gui.deleteLater)
        gui.mix_components = [dict(file='epoxy.csv', parts=99.9683), dict(file='fiber.csv', parts=0.0317)]
        gui._refresh_mix_components_list()
        self.assertIn('fiber.csv | 0.0317 vol%', gui.mix_list.item(1).text())
        gui.mix_candidates = [MixCandidate(
            score_db=-4.42, nominal_mean_db=-4.42, worst_mean_db=-4.42, avg_mean_db=-4.42, best_mean_db=-4.42,
            fractions=[0.999683, 0.000317], thickness_in=0.1, component_files=['epoxy.csv', 'fiber.csv'],
            rule='maxwell-garnett', objective_kind='performance', score_unit='dB', weight_fractions=[0.99945, 0.00055])]
        gui._refresh_mix_results_list()
        self.assertIn('vol=[epoxy: 99.9683% | fiber: 0.0317%] | wt=[epoxy: 99.945% | fiber: 0.055%]',
                      gui.mix_results_list.item(0).text())
        summary = gui._mix_display_summary(dict(component_names=['epoxy.csv', 'fiber.csv'], fractions=[0.999683, 0.000317],
                                                weight_fractions=[0.99945, 0.00055]))
        self.assertIn('Volume recipe: epoxy.csv: 99.9683% | fiber.csv: 0.0317%', summary)
        self.assertIn('Weight recipe: epoxy.csv: 99.945% | fiber.csv: 0.055%', summary)


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class ListedVerdict(unittest.TestCase):
    def test_pass_miss_and_the_warning_of_the_model(self):
        app = QApplication.instance() or QApplication([])
        gui = ui.ImpedanceGui()
        self.addCleanup(app.processEvents)
        self.addCleanup(gui.deleteLater)
        gui.mix_candidates = [MixCandidate(
            score_db=gap, nominal_mean_db=gap, worst_mean_db=gap, avg_mean_db=gap, best_mean_db=gap,
            fractions=[0.9, 0.1], thickness_in=0.1, component_files=['epoxy.csv', 'fiber.csv'],
            rule='maxwell-garnett', objective_kind='performance', score_unit='dB') for gap in (-0.1, 0.0, 0.1, -0.1)]
        gui.mix_plot_data = [dict(advisories=[])] * 3 + [dict(advisories=['Particles overlap.'])]
        gui._refresh_mix_results_list()
        rows = [gui.mix_results_list.item(i).text() for i in range(4)]
        self.assertEqual([('PASS' in row, 'MISS' in row, 'model warning' in row) for row in rows],
                         [(True, False, False), (True, False, False), (False, True, False), (True, False, True)])


if __name__ == '__main__':
    unittest.main()
