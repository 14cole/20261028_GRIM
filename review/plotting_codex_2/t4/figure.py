"""Rebuild the decision figure and print headline checks from saved evidence."""
import csv

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from sweep import NAMES, OUT, STEPS
from probe import ANGLE, pair


def rows(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def values(rs, key):
    return np.array([float(r[key]) for r in rs])


def summary():
    sweep = rows('sweep.csv')
    print(len(sweep)//24, 'geometries, max reference change', values(sweep, 'ref_delta_max_dB').max())
    print('mean coverage by stat', values(sweep, 'covered_n').reshape(-1, 4).mean(axis=0)/256)
    print('coverage range', values(sweep, 'covered_n').min(), values(sweep, 'covered_n').max())
    for q in STEPS:
        cells = [r for r in sweep if float(r['q']) == q]
        print('q', q, 'worst geometry p95 by stat',
              values(cells, 'p95_abs_dB').reshape(-1, 4).max(axis=0),
              'max', values(cells, 'max_abs_dB').max())
        for w in (2, 8, 32, 128):
            group = [r for r in cells if int(r['cycles']) == w]
            print(w, values(group, 'p95_abs_dB').reshape(-1, 4).max(axis=0).round(3))
    for r in sweep:
        if (r['axis_unit'], r['D_m'], r['GHz_at_center_or_start'], r['q'], r['stat']) == (
                'deg', '10', '10', '0.125', 'mean'):
            print('looks, effective', r['looks'], r['mean_Neff'])
    for name in ('pairs.csv', 'density.csv'):
        print(name, 'max backend error', values(rows(name), 'math_max_dB').max())
    tools = rows('tool_looks.csv')
    for tool in sorted(set(r['tool'] for r in tools)):
        err = abs(values([r for r in tools if r['tool'] == tool], 'delta_dB'))
        print(tool, err.size, *(sum(err > i) for i in (1, 3, 5)))


def plot():
    data = rows('sweep.csv')
    fig = plt.figure(figsize=(12, 8), facecolor='#f8f8f5')
    gs = fig.add_gridspec(2, 2, height_ratios=(1, 1.04), top=.85, bottom=.10,
                          left=.09, right=.96, wspace=.31, hspace=.52)
    fig.text(.09, .936, 'Sampling a radar signature', fontsize=20, weight='bold', color='#132b42')
    fig.text(.09, .895, 'q is the largest local fringe rate allowed by the diameter times the step. '
             'Smaller q means finer sampling.', fontsize=11)
    for i, w in enumerate((2, 32)):
        ax = fig.add_subplot(gs[0, i])
        for name, col, marker in zip(NAMES, ('#265f93', '#aa430f', '#108369', '#755499'), 'osD^'):
            vals = [max(float(r['p95_abs_dB']) for r in data if int(r['cycles']) == w
                        and float(r['q']) == q and r['stat'] == name) for q in STEPS]
            ax.plot(np.arange(6), vals, color=col, marker=marker, label=name)
        ax.set_xticks(range(6), ['1/16', '1/8', '1/4', '1/2', '1', '2'])
        ax.set_xlabel('q')
        ax.set_title(f'{w} fringe periods of coverage', loc='left', weight='bold')
        ax.set_yscale('log')
        ax.set_ylim(.008, 10)
        ax.set_yticks([.01, .03, .1, .3, 1, 3, 10], ['0.01', '0.03', '0.1', '0.3', '1', '3', '10'])
        ax.grid(axis='y', alpha=.25)
        ax.axhline(3, color='#9b2a37', ls='--')
        if i == 0:
            ax.set_ylabel('95th percentile of |error| (dB)')
        else:
            ax.legend(ncols=4, fontsize=8, frameon=False, loc='upper left')
    ax = fig.add_subplot(gs[1, :])
    x = np.linspace(-1, 1, 1001)
    t = np.arange(-.875, 1, .25)
    f = lambda v: 20*np.log10(abs(pair(np.sin(np.radians(ANGLE*v))/np.radians(ANGLE))))
    ax.plot(x*ANGLE, f(x), color='#265f93', label='True two-point return', lw=2)
    ax.scatter(t*ANGLE, f(t), color='#aa430f', s=45, label='Measured samples', zorder=4)
    ax.axhline(2.57679, color='#108369', ls='--', label='True median +2.58 dB')
    ax.axhline(-2.69717, color='#aa430f', ls=':', lw=2, label='Sample median −2.70 dB')
    ax.set(xlabel='Azimuth (degrees)', ylabel='Level (dB)', xlim=(-ANGLE, ANGLE))
    ax.set_title('Two strong scatterers shift the sample median by 5.27 dB at q = 1/4', loc='left', weight='bold')
    ax.legend(ncols=2, fontsize=9, loc='lower right', framealpha=1)
    fig.text(.09, .021, 'Top panels show the worst geometry among the cloud trials. Bottom shows '
             '2 of 8 periods at 10 GHz, 10 m spacing and a half-step offset.', fontsize=9)
    fig.savefig(OUT/'sampling.png', dpi=140)


if __name__ == '__main__':
    summary()
    plot()
