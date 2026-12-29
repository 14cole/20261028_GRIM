"""The picture of this page: edge_plot.py CURVES.npz OUT.png (CURVES.npz comes from "thin_edges.py CHECKOUT curves CURVES.npz")"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID, FOUND, MISSED = '#191919', '#666666', '#e4e4e4', '#257de0', '#f47230'
plt.rcParams.update({'figure.dpi': 100, 'font.size': 12, 'text.color': INK, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#b5b5b5',
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.titlesize': 13, 'axes.titleweight': 'bold'})
data = np.load(sys.argv[1])
angle = data['angles']
figure = plt.figure(figsize=(14.5, 8.6), layout='constrained')
grid = figure.add_gridspec(2, 3, width_ratios=(.8, 1, 1))

for row, (steps, color, title) in enumerate(((12, MISSED, 'Fine mesh: 12 steps of 15°\nGRIM finds no edge'), (4, FOUND, 'Coarse mesh: 4 steps of 45°\nGRIM finds an edge'))):
    axis = figure.add_subplot(grid[row, 0])
    a = np.radians(np.linspace(90, -90, steps + 1))
    x, y = .125 * np.cos(a) - .125, .125 * np.sin(a)
    axis.fill([-.42, *x, -.42], [.125, *y, -.125], color='#efefef', lw=0)
    axis.plot([-.42, x[0]], [.125, .125], [-.42, x[0]], [-.125, -.125], color='#8c8c8c', lw=1.6)
    axis.plot(x, y, color=color, lw=2.4, marker='o', ms=6.5, mec='white', mew=1.2)
    axis.set(xlim=(-.44, .3), ylim=(-.27, .27), aspect='equal')
    axis.axis('off')
    axis.set_title(title, loc='left')
    axis.text(-.40, 0, 'fin, cut through\n0.25 in thick', va='center', fontsize=11, color=SOFT)
    if not row:
        axis.plot([.02, .29], [0, 0], color='#8c8c8c', lw=1.2, ls=(0, (4, 3)))
        axis.annotate('', xy=(.02, .012), xytext=(.25, .16), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.4))
        turn = np.radians(np.linspace(0, 32.5, 20))
        axis.plot(.02 + .17 * np.cos(turn), .17 * np.sin(turn), color='#8c8c8c', lw=1.2)
        axis.text(.2, .045, 'angle', fontsize=11, color=SOFT)
        axis.text(.14, .19, 'radar', fontsize=11)

tops, belows = [], []
for column, (pol, name) in enumerate(((1, 'HH, field along the edge'), (0, 'VV, field across the fin'))):
    top = figure.add_subplot(grid[0, column + 1], sharey=tops[0] if tops else None)
    below = figure.add_subplot(grid[1, column + 1], sharex=top, sharey=belows[0] if belows else None)
    tops.append(top); belows.append(below)
    top.plot(angle, data['exact'][pol], color=INK, lw=3.4, alpha=.3, solid_capstyle='round', label='Exact (GHOST)')
    below.axhspan(-3, 3, color='#ebebeb', zorder=0, lw=0, label='Within 3 dB of exact')
    below.axhline(0, color='#b5b5b5', lw=1)
    for key, color, label in (('missed', MISSED, 'PO, edge not found (fine mesh)'), ('found', FOUND, 'PO, edge found (coarse mesh)')):
        top.plot(angle, data[key][pol], color=color, lw=2, label=label)
        below.plot(angle, data[key][pol] - data['exact'][pol], color=color, lw=2)
        off = data[key][pol] - data['exact'][pol]
        print(f'{name}, {key}: from {off.min():+.1f} to {off.max():+.1f} dB, within 3 dB {100 * np.mean(np.abs(off) <= 3):.0f}%')
    top.set_title(f'{name}: level', loc='left')
    below.set_title('Difference from exact', loc='left')
    below.set_xlabel('Angle from the plane of the fin (deg)')
    top.tick_params(labelbottom=False)
tops[0].set(ylabel='dBsm, 1 m of fin', ylim=(-40, 12), xlim=(0, 60), xticks=range(0, 61, 10))
tops[1].set(xlim=(0, 60), xticks=range(0, 61, 10))
belows[0].set(ylabel='dB', ylim=(-18, 31), yticks=range(-15, 31, 5))
figure.suptitle('One fin, two meshes: 12 in deep, 0.25 in thick, round front edge, 3 GHz, bare metal', x=.01, ha='left', fontsize=14, fontweight='bold')
marks = [mark for axis in (tops[0], belows[0]) for mark in axis.get_legend_handles_labels()[0]]
figure.legend(handles=marks, loc='outside lower center', ncols=4, frameon=False, fontsize=12)
figure.savefig(sys.argv[2], dpi=130, facecolor='white')
