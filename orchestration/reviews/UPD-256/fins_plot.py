"""fins_plot.py FINS.npz OUT.png [ELEVATION_NUMBER]: level and difference over the angle off the nose, two fins of the example rocket alone, PO before and now against full wave (FINS.npz comes from example_fins_rwg.py)."""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID, NOW, BEFORE = '#191919', '#666666', '#e4e4e4', '#257de0', '#f47230'
plt.rcParams.update({'figure.dpi': 100, 'font.size': 12, 'text.color': INK, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#b5b5b5',
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.titlesize': 13, 'axes.titleweight': 'bold'})
data = np.load(sys.argv[1])
number = int(sys.argv[3]) if len(sys.argv) > 3 else 0
off, ghz, elevation = data['off'], float(data['ghz']), float(data['elevations'][number])
figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout='constrained', sharex=True, sharey='row', height_ratios=(1.15, 1))
for column, pol in enumerate(('VV', 'HH')):
    top, below = axes[:, column]
    exact = data['exact'][:, number, column]
    top.plot(off, exact, color=INK, lw=3.4, alpha=.3, solid_capstyle='round', label='Full wave')
    below.axhspan(-3, 3, color='#ebebeb', zorder=0, lw=0, label='Within 3 dB of full wave')
    below.axhline(0, color='#b5b5b5', lw=1)
    for key, color, label in (('before', BEFORE, 'PO in main'), ('now', NOW, 'PO with UPD-256')):
        x = data[key][:, number, column]
        top.plot(off, x, color=color, lw=2, label=label)
        below.plot(off, x - exact, color=color, lw=2)
        print(f'{pol}, {key}: within 3 dB {np.mean(abs(x - exact) <= 3):.0%}')
    top.set_title(f'{pol}: level', loc='left')
    below.set_title('PO less full wave', loc='left')
    below.set_xlabel('Angle off the nose (deg)')
axes[0, 0].set(ylabel='dBsm', ylim=(-52, 14), xlim=(0, 180), xticks=range(0, 181, 30))
axes[1, 0].set(ylabel='dB', ylim=(-21, 21), yticks=range(-20, 21, 5))
figure.suptitle(f'Two fins of the example rocket alone, {ghz:g} GHz, elevation {elevation:g} deg, bare metal', x=.01, ha='left', fontsize=14, fontweight='bold')
marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
figure.legend(handles=marks, loc='outside lower center', ncols=4, frameon=False, fontsize=12)
figure.savefig(sys.argv[2], dpi=130, facecolor='white')
