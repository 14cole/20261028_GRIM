"""random_polar.py CHECKOUT SEED SECONDS: GRIM's polar axes (UPD-259) under random changes of the scale, against the place that each sample must have.
A curve, a band and markers; the smallest and largest level, the zero direction, the sense of rotation and the size of the window change in random order, some of them several times between two drawings.
After each drawing the path that Matplotlib really drew is compared with the levels: a level below the smallest one belongs in the center. A curve on the plain polar axes shows the old fault for comparison."""
import os
import sys
import time

sys.dont_write_bytecode = True
os.environ['MPLBACKEND'] = 'Agg'
import numpy as np

tree, seed, much = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [tree, tree + '/tools/GHOST']
import matplotlib.pyplot as plt                                           # noqa: E402
from GRIM_Backend.plotting.polar_axes import GrimPolarAxes                # noqa: E402

begun, number = time.time(), 0
looked = {'GRIM': 0, 'plain': 0}
off = {'GRIM': 0, 'plain': 0}
worst = {'GRIM': 0., 'plain': 0.}
while time.time() - begun < much:
    rng = np.random.default_rng([seed, number])
    number += 1
    n = int(rng.integers(8, 400))
    angle = np.sort(rng.uniform(0, 2 * np.pi, n))
    level = rng.uniform(-60, 10, n)
    level[rng.random(n) < rng.choice([0., .05])] = np.nan
    for name in ('GRIM', 'plain') if number % 5 == 0 else ('GRIM',):
        rng = np.random.default_rng([seed, number, 1])
        figure = plt.figure(figsize=(4, 4), dpi=100)
        axes = figure.add_subplot(axes_class=GrimPolarAxes) if name == 'GRIM' else figure.add_subplot(projection='polar')
        line, = axes.plot(angle, level, lw=1)
        band = axes.fill_between(angle, np.nan_to_num(level, nan=-10.) - 5, np.nan_to_num(level, nan=-10.) + 5, alpha=.3)
        marks, = axes.plot(angle[::5], level[::5], ls='', marker='o')
        low, high = -40., 10.
        axes.set_ylim(low, high)
        zero, sense = 0., 1
        for change in range(int(rng.integers(2, 7))):
            for _ in range(int(rng.integers(1, 4))):
                what = rng.integers(0, 5)
                if what == 0:
                    low = float(rng.uniform(-70, high - 5))
                    axes.set_ylim(low, high)
                elif what == 1:
                    high = float(rng.uniform(low + 5, 30))
                    axes.set_ylim(low, high)
                elif what == 2:
                    zero = float(rng.uniform(-3, 3))
                    axes.set_theta_offset(zero)
                elif what == 3:
                    sense = -sense
                    axes.set_theta_direction(sense)
                else:
                    figure.set_size_inches(*rng.uniform(3, 6, 2))
            figure.canvas.draw()
            box = axes.bbox
            middle, radius = np.array([box.x0 + box.width / 2, box.y0 + box.height / 2]), min(box.width, box.height) / 2

            def place(a, r):
                share = np.clip((r - low) / (high - low), 0., None)
                return middle + radius * (share * np.stack([np.cos(sense * a + zero), np.sin(sense * a + zero)])).T

            drawn = line._transformed_path.get_transformed_path_and_affine()
            found = drawn[1].transform(drawn[0].vertices)
            want = place(angle, level)
            good = np.isfinite(level) & np.isfinite(found).all(axis=1) if len(found) == n else np.zeros(n, bool)
            looked[name] += 1
            far = float(np.abs(found[good] - want[good]).max()) if good.any() else np.inf
            # Every sample of the curve must be there.
            if good.sum() != np.isfinite(level).sum():
                far = np.inf
            dots = marks._transformed_path.get_transformed_points_and_affine()
            dots = dots[1].transform(dots[0].vertices)
            # Markers below the smallest level stay hidden.
            shown = np.isfinite(level[::5]) & (np.nan_to_num(level[::5], nan=-1e9) >= low)
            if name == 'GRIM' and (np.isfinite(dots).all(axis=1) != shown).any():
                far = np.inf
            elif shown.any():
                far = max(far, float(np.abs(dots[shown] - want[::5][shown]).max()))
            band_drawn = band.get_transform().transform_path(band.get_paths()[0]).vertices
            band_want = place(band.get_paths()[0].vertices[:, 0], band.get_paths()[0].vertices[:, 1])
            if len(band_drawn) == len(band_want):
                far = max(far, float(np.abs(band_drawn - band_want).max()))
            if far > .5:
                off[name] += 1
                worst[name] = max(worst[name], min(far, 1e6))
                if name == 'GRIM' and off[name] < 6:
                    print('off', seed, number - 1, change, round(far, 2), low, high, zero, sense)
        plt.close(figure)
print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: ' + '; '.join(f'{name} axes: {off[name]} of {looked[name]} drawings with a curve or band in a wrong place' + (f', by up to {worst[name]:.0f} pixels' if off[name] else '') for name in looked))
