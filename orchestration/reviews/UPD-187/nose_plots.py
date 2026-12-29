"""The pictures of this page: nose_plots.py BEFORE.npz NOW.npz FOLDER

Level and difference over the angle from the nose, for a rocket body without fins at 3 GHz: the exact solution, main before UPD-187 and UPD-187.
The numbers come from nose_data.py, one file for each version.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID, NOW, BEFORE = '#191919', '#666666', '#e4e4e4', '#257de0', '#f47230'
plt.rcParams.update({'figure.dpi': 100, 'font.size': 12, 'text.color': INK, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#b5b5b5',
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.titlesize': 13, 'axes.titleweight': 'bold'})
before, now = (np.load(path) for path in sys.argv[1:3])
angle, pols = before['angles'], [str(name) for name in before['pols']]
place = np.searchsorted(before['exact_aspects'], np.abs(angle))
level = lambda field: 20 * np.log10(np.abs(field) + 1e-9)
exact = {'VV': 10 * np.log10(4 * np.pi * before['exact'][1][place] ** 2), 'HH': 10 * np.log10(4 * np.pi * before['exact'][0][place] ** 2)}
for mode, title in (('alone', 'PO alone'), ('ghost', 'PO with “Solve the round body with GHOST”')):
    figure, axes = plt.subplots(2, 2, figsize=(13, 8.4), sharex=True, sharey='row', layout='constrained')
    for column, pol in enumerate(('VV', 'HH')):
        top, below = axes[:, column]
        old, new = (level(data[mode][:, pols.index(pol)]) for data in (before, now))
        top.plot(angle, exact[pol], color=INK, lw=3.2, alpha=.3, solid_capstyle='round', label='Exact (GHOST’s solver for round bodies)')
        top.plot(angle, old, color=BEFORE, lw=1.8, label='Before')
        top.plot(angle, new, color=NOW, lw=1.8, label='With the correction')
        top.set_title(f'{pol}: level', loc='left')
        below.axhspan(-3, 3, color='#ebebeb', zorder=0, lw=0, label='Within 3 dB of exact')
        below.axhline(0, color='#b5b5b5', lw=1)
        below.plot(angle, old - exact[pol], color=BEFORE, lw=1.8)
        below.plot(angle, new - exact[pol], color=NOW, lw=1.8)
        below.set_title(f'{pol}: difference from exact', loc='left')
        below.set_xlabel('Angle from the nose (deg)')
        share = [100 * np.mean(np.abs((run - exact[pol])[np.abs(angle) <= 3]) <= 3) for run in (old, new)]
        print(f'{title}, {pol}: looks within 3 dB from 0 to 3 deg {share[0]:.0f}% -> {share[1]:.0f}%')
    axes[0, 0].set_ylabel('dBsm'); axes[1, 0].set_ylabel('dB')
    axes[0, 0].set_ylim(-50, -8); axes[1, 0].set_ylim(-26, 12)
    axes[0, 0].set_xlim(-30, 30); axes[0, 0].set_xticks(range(-30, 31, 10))
    figure.suptitle(f'{title}\nRocket body, 96 in long, 8 in wide, no fins, bare metal, mesh of irregular triangles, 3 GHz, elevation 0', x=.01, ha='left', fontsize=13.5)
    marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
    figure.legend(handles=marks, loc='outside lower center', ncols=4, frameon=False, fontsize=12)
    figure.savefig(Path(sys.argv[3]) / f'nose_{mode}.png', dpi=130, facecolor='white')
