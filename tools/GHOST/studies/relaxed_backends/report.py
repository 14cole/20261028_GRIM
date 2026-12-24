"""Tables (markdown, on stdout) and charts of the results in ``results/`` or ``--results``.

    python report.py [--charts] [--results FOLDER]

``matrix.jsonl``, ``fine.jsonl`` (1801 angles), ``degree3.jsonl`` (P3 elements),
``condition.jsonl`` (methods with +condition), ``checked.jsonl`` (methods with
+checked), ``sweep.jsonl`` (methods skeleton@TOL) and ``first.jsonl`` (without
and with ``GHOST_SKELETON_TOLERANCE``) come from matrix.py, ``random.jsonl`` from
fuzz.py, ``random_first.jsonl`` from fuzz.py with ``GHOST_SKELETON_TOLERANCE``
and ``random_condition.jsonl`` from fuzz.py with --any-condition: the scenes
that were handed over for their condition number.
``random_new.jsonl`` has seeds that were drawn after the last change of the
solver. Files that a folder lacks are left out. The charts are saved beside them.
A star marks solves that the skeleton solver left to the default backend.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE/'results'
NAMES = {'dense': 'Dense LU', 'hmatrix': 'H-matrix (default)', 'hmatrix-batch64': 'H-matrix, 64 angles at a time',
         'skeleton': 'Skeleton'}
VARIANTS = {'hmatrix-batch64': 'as it is, 64 angles at a time', 'hmatrix-loosened': 'loosened to 1e-8',
            'hmatrix-single': 'single precision', 'skeleton': 'Skeleton'}
COLORS = {'skeleton': '#257de0', 'hmatrix': '#f47230', 'hmatrix-batch64': '#00b894', 'dense': '#6a4ce2'}
MARKS = {'skeleton': 'o', 'hmatrix': 's', 'hmatrix-batch64': 'D', 'dense': '^'}
CROWDED = ('layers', 'plates', 'comb')
INK, SOFT, GRID = '#1f2933', '#5f6b7a', '#e4e8ec'


def load(name):
    path = RESULTS/name
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def load_sweep():
    return [dict(r, tolerance=float(r['label'].split('@')[1])) for r in load('sweep.jsonl')
            if '@' in r['label'] and not r.get('failure')]


def best(rows):
    """{(case, threads): {label: row}}: least CPU time and least peak over repeated runs."""
    out = {}
    for r in rows:
        if r.get('failure'):
            continue
        held = out.setdefault((r['case'], r['threads']), {})
        old = held.get(r['label'])
        if old:
            r = dict(r, **{k: min(r[k], old[k]) for k in ('peak_mib', 'cpu_seconds', 'seconds')})
        held[r['label']] = r
    for held in out.values():       # dense LU as the package runs it; the whole matrix gave the reference
        if 'dense-mirror' in held:
            held['dense'] = dict(held.pop('dense-mirror'), error=None)
    return out


def error(row, key='db_60'):
    e = row.get('error')
    return max(v[key] for v in e.values()) if e else None


def guards(row):
    """Per polarization, ten times one estimate of the error or five times the other."""
    values = lambda key: np.concatenate([np.atleast_1d(v) for v in row[key]])
    return np.maximum(10*values('estimate_db'), 5*values('norms_db'))


def guard(row):
    """What the skeleton solver compares with its target: the larger one of both polarizations."""
    return max(guards(row))


def over(rows, floor=1e-9):
    """Largest error over estimate, as the solver takes them and for a polarization by itself."""
    return (max((max(r['error_db'])/guard(r) for r in rows if max(r['error_db']) > floor), default=0),
            max((e/g for r in rows for e, g in zip(r['error_db'], guards(r)) if e > floor), default=0))


def conditions(rows):
    """Sampled over exact condition number, the larger one of both polarizations."""
    ratio = np.array([max(r['quality']['condition'])/max(r['dense_quality']['condition']) for r in rows])
    if len(ratio):
        print('Sampled over exact condition number: %.2f to %.1f, 90 %% of %d within %.2f and %.1f, median %.2f; %d below a half, %d below a third' % (
            ratio.min(), ratio.max(), len(ratio), *np.quantile(ratio, [.05, .95]), np.median(ratio), sum(ratio < 1/2), sum(ratio < 1/3)))


def size(row):
    return next(iter(row.values()))['dofs']


def costs(title, data, methods, against):
    """Peak memory, wall time and error of ``methods``, and how much less the skeleton solver takes than ``against``."""
    methods = {m: name for m, name in methods.items() if any(m in row for row in data.values())}
    against = against if against in methods and 'skeleton' in methods else None
    print('\n### %s\n' % title)
    print('| case | unknowns | '+' | '.join('%s: MiB / s / dB' % x for x in methods.values())
          + (' | RAM | time |' if against else ' |'))
    print('|---|---:|'+'---:|'*(len(methods)+2*bool(against)))
    for case, row in sorted(data.items(), key=lambda x: size(x[1])):
        cells = [case, '{:,}'.format(size(row))]
        for m in methods:
            r, e = row.get(m), m in row and error(row[m])
            cells.append('–' if r is None else '{:,.0f} / {:,.0f} / {}{}'.format(
                r['peak_mib'], r['seconds'], 'reference' if e is None else '%.0e' % e,
                '*' if m == 'skeleton' and r['backend'] != 'cpu_skeleton' else ''))
        if against:
            ratio = [row[against][k]/row['skeleton'][k] if against in row and 'skeleton' in row else None for k in ('peak_mib', 'seconds')]
            cells += ['–' if x is None else '%.1f×' % x for x in ratio]
        print('| '+' | '.join(cells)+' |')


def tables():
    data = best(load('matrix.jsonl'))
    of = lambda threads, inside: {case: row for (case, t), row in data.items()
                                  if t == threads and inside == (case.split(':')[0] in CROWDED)}
    for threads in sorted({t for _, t in data}, reverse=True):
        words = '%d thread%s' % (threads, 's' if threads > 1 else '')
        costs(words, of(threads, False), NAMES, 'hmatrix' if threads > 1 else 'hmatrix-batch64')
        if of(threads, True):
            costs('Crowded scenes, '+words, of(threads, True), NAMES, 'hmatrix' if threads > 1 else 'hmatrix-batch64')
    four = {c: row for c, row in of(4, False).items() if 'hmatrix-loosened' in row}
    if four:
        costs('The default backend changed, 4 threads', four, VARIANTS, None)
    fine = {case: row for (case, _), row in best(load('fine.jsonl')).items()}
    if fine:
        costs('1801 angles, 4 threads', fine, dict(NAMES, **VARIANTS), None)
    third = {case: row for (case, _), row in best(load('degree3.jsonl')).items()}
    if third:
        costs('P3 elements, 4 threads', third, NAMES, 'hmatrix')
    checked = best([dict(r, label=r['label'].replace('+checked', '')) for r in load('checked.jsonl')])
    for threads in sorted({t for _, t in checked}, reverse=True):
        costs('Converged mesh found automatically, %d thread%s' % (threads, 's' if threads > 1 else ''),
              {c: row for (c, t), row in checked.items() if t == threads}, NAMES, 'hmatrix')
    numbers = {(case, degree): row for degree in (1, 3) for (case, _), row in
               best([r for r in load('condition.jsonl') if r['degree'] == degree]).items()
               if 'hmatrix+condition' in row and 'skeleton+condition' in row}
    if numbers:
        print('\n### With a condition number, %s threads\n' % ' or '.join(sorted({str(r['threads']) for r in load('condition.jsonl')})))
        print('| case | elements | H-matrix (default): MiB / s / condition | Skeleton: MiB / s / condition | RAM | time |')
        print('|---|---|---:|---:|---:|---:|')
        for (case, degree), row in sorted(numbers.items(), key=lambda x: (x[0][1], size(x[1]))):
            old, new = row['hmatrix+condition'], row['skeleton+condition']
            print('| %s | P%d | %s | %s%s | %.1f× | %.1f× |' % (case, degree, *(
                '{:,.0f} / {:,.0f} / {:.1e}'.format(r['peak_mib'], r['seconds'], r['condition']) for r in (old, new)),
                '' if new['backend'] == 'cpu_skeleton' else '*', *(old[k]/new[k] for k in ('peak_mib', 'seconds'))))
    plans = [(r['planned_mib']/r['peak_mib'], c, t) for (c, t), row in data.items() for m, r in row.items()
             if m == 'skeleton' and r.get('planned_mib') and r['backend'] == 'cpu_skeleton']
    if plans:
        print('\nPlanned over measured memory of the skeleton solver: %.2f (%s, %d threads) to %.2f (%s, %d threads), median %.2f\n' % (
            *min(plans), *max(plans), np.median([x[0] for x in plans])))
    if data:
        print('\n### CPU seconds\n')
        print('| case | threads | '+' | '.join(NAMES.values())+' |')
        print('|---|---:|'+'---:|'*len(NAMES))
    for (case, t), row in sorted(data.items(), key=lambda x: (-x[0][1], size(x[1]))):
        print('| %s | %d | %s |' % (case, t, ' | '.join('%.0f' % row[m]['cpu_seconds'] if m in row else '–' for m in NAMES)))
    sweep = load_sweep()
    if sweep:
        tolerances = sorted({r['tolerance'] for r in sweep}, reverse=True)
        for title, value in (('Largest error in dB within 60 dB of the peak', lambda r: '%.0e' % error(r)),
                             ('Peak MiB', lambda r: '%.0f' % r['peak_mib']), ('Seconds', lambda r: '%.0f' % r['seconds'])):
            print('\n### %s, by tolerance\n' % title)
            print('| case | '+' | '.join('%.0e' % t for t in tolerances)+' |'); print('|---|'+'---:|'*len(tolerances))
            for case in dict.fromkeys(r['case'] for r in sweep):
                rows = {r['tolerance']: r for r in sweep if r['case'] == case}
                print('| %s | %s |' % (case, ' | '.join(value(rows[t]) if t in rows else '–' for t in tolerances)))
    first = {}
    for r in load('first.jsonl'):
        first.setdefault(r['start'], {})[r['case'], r['threads']] = r
    if len(first) > 1 and 1e-10 in first:
        print('\n### Tolerance of the first attempt\n')
        print('| first attempt | runs | solved twice or more | wall time | CPU time | peak memory |\n|---:|---:|---:|---:|---:|---:|')
        for start, rows in sorted(first.items()):
            rows = {c: r for c, r in rows.items() if c in first[1e-10]}
            if not rows:
                continue
            less = [math.exp(np.mean([math.log(r[k]/first[1e-10][c][k]) for c, r in rows.items()])) for k in ('seconds', 'cpu_seconds', 'peak_mib')]
            print('| %.0e | %d | %d | %s |' % (start, len(rows), sum(r['factors'][0]['compressed']['solves'] > 1 for r in rows.values()),
                                               ' | '.join('%.2f×' % x for x in less)))
    starts = {}
    for r in load('random_first.jsonl'):
        starts.setdefault(r['start'], []).append(r)
    same = {(r['seed'], r['frequency']) for rows in starts.values() for r in rows}
    if same:
        starts[1e-10] = [r for r in load('random.jsonl') if (r['seed'], r['frequency']) in same]
    if len(starts) > 1:
        print('\n### Random problems by the tolerance of the first attempt\n')
        print('| first attempt | scenes | solved twice or more | compared with dense LU | largest error, dB | largest error over estimate | of one polarization alone |')
        print('|---:|---:|---:|---:|---:|---:|---:|')
        for start, rows in sorted(starts.items()):
            served = [r for r in rows if r.get('backend') == 'cpu_skeleton']
            known = [r for r in served if 'error_db' in r]
            print('| %.0e | %d | %d | %d | %.0e | %.2f | %.2f |' % (start, len(rows), sum(max(r['solves']) > 1 for r in served), len(known),
                  max((max(r['error_db']) for r in known), default=0), *over(known)))
    for title, name in (('Random problems at default settings', 'random.jsonl'), ('New random problems at default settings', 'random_new.jsonl')):
        if load(name):
            families(title, load(name))
    free = {(r['seed'], r['frequency']): r for name in ('random.jsonl', 'random_new.jsonl', 'random_condition.jsonl') for r in load(name)}
    free = [r for r in free.values() if r.get('backend') == 'cpu_skeleton' and 'dense_quality' in r]
    if load('random_condition.jsonl'):
        print('\n### Condition numbers of random problems without a limit\n')
        for title, low, high in (('all', 0, math.inf), ('exact number above 1e5', 1e5, math.inf), ('exact number above the limit of 1e6', 1e6, math.inf)):
            print('- %s: ' % title, end='')
            conditions([r for r in free if low <= max(r['dense_quality']['condition']) < high])


def families(title, fuzz):
    """Errors of random scenes by kind, and their condition numbers."""
    print('\n### %s\n' % title)
    print('| family | scenes | compared with dense LU | served by the skeleton solver | median error, dB | 99 % | largest | above 1e-4 dB | above the estimate |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    seeds = {'bodies of all kinds': (0, 10000), 'arrays of small bodies': (10000, 20000), 'uneven panels': (20000, 30000),
             'walls about one panel thick': (30000, 40000), 'weak foam tubes and tiny bodies': (40000, 50000),
             'fine beside coarse panels': (50000, 60000), 'coarse P2 and P3 meshes': (60000, 10**9)}
    rows_of = {name: [r for r in fuzz if low <= r['seed'] < high and r['frequency'] == 1] for name, (low, high) in seeds.items()}
    rows_of['near a resonance (seed 150)'] = [r for r in fuzz if r['frequency'] != 1]
    for name, rows in rows_of.items():
        served = [r for r in rows if r.get('backend') == 'cpu_skeleton' and 'error_db' in r]
        use = [max(r['error_db']) for r in served]
        if rows:
            print('| %s | %d | %d | %d | %s | %d | %d |' % (name, len(rows), sum('error_db' in r for r in rows),
                  sum(r.get('backend') == 'cpu_skeleton' for r in rows),
                  '%.0e | %.0e | %.0e' % (np.median(use), np.quantile(use, .99), max(use)) if use else '– | – | –',
                  sum(e > 1e-4 for e in use), sum(e > max(guard(r), 1e-10) for e, r in zip(use, served))))
    served = [r for r in fuzz if r.get('backend') == 'cpu_skeleton']
    known = [r for r in served if 'error_db' in r]
    left = [r for r in fuzz if r.get('backend') not in (None, 'cpu_skeleton')]
    reasons = [r['fallback'][0] for r in left]
    print('\n%d scenes, %d compared; %d served, %d of them solved twice; %d served and compared, largest error over estimate %.2f, of one polarization alone %.2f' % (
        len(fuzz), sum('error_db' in r for r in fuzz), len(served), sum(max(r['solves']) > 1 for r in served), len(known), *over(known)))
    print('%d handed over (%d for the error, %d for the condition number), %d compared, %d of them above 1e-4 dB, up to %.0e; %d failed' % (
        len(left), sum('Estimated error' in x for x in reasons), sum('condition number' in x for x in reasons),
        sum('error_db' in r for r in left), sum(max(r['error_db']) > 1e-4 for r in left if 'error_db' in r),
        max((max(r['error_db']) for r in left if 'error_db' in r), default=0), sum('exception' in r for r in fuzz)))
    conditions(known)


def style(ax):
    for side in ('top', 'right', 'left'):
        ax.spines[side].set_visible(False)
    ax.spines['bottom'].set_color(GRID)
    ax.tick_params(length=0, colors=SOFT, labelsize=9)
    ax.set_axisbelow(True)


def dots(ax, data, cases, key, title, unit):
    """One line per case and one dot per method: lengths would say nothing on a logarithmic axis."""
    for j, case in enumerate(cases):
        found = {m: data[case][m][key] for m in COLORS if m in data[case]}
        ax.plot([min(found.values()), max(found.values())], [j, j], color=GRID, linewidth=2, zorder=1, solid_capstyle='round')
        for m, value in found.items():
            ax.scatter(value, j, s=74, color=COLORS[m], edgecolors='white', linewidths=1.5, zorder=4 if m == 'skeleton' else 3,
                       marker=MARKS[m], label=NAMES[m])
            if m in ('skeleton', 'hmatrix'):
                ax.annotate('{:,.0f}'.format(value), (value, j), xytext=(0, 9 if m == 'skeleton' else -9), textcoords='offset points',
                            ha='center', va='bottom' if m == 'skeleton' else 'top', fontsize=8, color=INK)
    ax.set_yticks(range(len(cases)), ['%s   %s unknowns' % (c, '{:,}'.format(size(data[c]))) for c in cases])
    ax.tick_params(axis='y', labelcolor=INK)
    ax.set_ylim(len(cases)-.45, -.6)
    ax.set_xscale('log')
    low, high = ax.get_xlim()
    ticks = [x for d in range(-1, 7) for x in (10**d, 2*10**d, 5*10**d) if low <= x <= high]
    ax.set_xticks(ticks, ['{:,g}'.format(x) for x in ticks]); ax.minorticks_off()
    ax.grid(axis='x', color=GRID, linewidth=.8)
    ax.set_title(title, loc='left', fontsize=11, color=INK, fontweight='bold')
    ax.set_xlabel(unit+', logarithmic scale', fontsize=9, color=SOFT)
    style(ax)


def charts():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    data = {c: row for (c, t), row in best(load('matrix.jsonl')).items() if t == 4 and c.split(':')[0] not in CROWDED}
    cases = [c for c in sorted(data, key=lambda c: -next(iter(data[c].values()))['dofs']) if 'skeleton' in data[c]]
    if cases:
        fig, axes = plt.subplots(1, 2, figsize=(12, .5*len(cases)+1.7), sharey=True, constrained_layout=True)
        dots(axes[0], data, cases, 'peak_mib', 'Peak memory of the process', 'MiB')
        dots(axes[1], data, cases, 'seconds', 'Wall time, 4 threads', 'seconds')
        handles, labels = axes[0].get_legend_handles_labels()
        order = [labels.index(NAMES[m]) for m in COLORS if NAMES[m] in labels]
        fig.legend([handles[i] for i in order], [labels[i] for i in order], loc='outside upper left', ncols=4, frameon=False, fontsize=9)
        fig.savefig(RESULTS/'cost.png', dpi=160); plt.close(fig)

    fuzz = [r for r in load('random.jsonl')+load('random_new.jsonl') if r.get('backend') == 'cpu_skeleton' and 'error_db' in r]
    if fuzz:
        error_ = np.maximum([max(r['error_db']) for r in fuzz], 1e-11)
        guarded = np.maximum([guard(r) for r in fuzz], 1e-11)
        fig, ax = plt.subplots(figsize=(6.4, 5.2), constrained_layout=True)
        ax.scatter(guarded, error_, s=16, color=COLORS['skeleton'], alpha=.55, linewidths=0)
        ax.axhline(1e-4, color=INK, linewidth=1); ax.axvline(1e-4, color=SOFT, linewidth=1, linestyle=(0, (4, 3)))
        ax.annotate('target: 1e-4 dB', (1.3e-11, 1.25e-4), fontsize=9, color=INK)
        ax.annotate('a solve beyond\nis repeated', (8e-5, 2e-11), fontsize=9, color=SOFT, ha='right')
        ax.plot([1e-11, 1e-3], [1e-11, 1e-3], color=SOFT, linewidth=1, zorder=0)
        ax.annotate('error = estimate', (3e-10, 4.5e-10), fontsize=9, color=SOFT, rotation=45, rotation_mode='anchor')
        ax.set(xscale='log', yscale='log', xlim=(1e-11, 1e-3), ylim=(1e-11, 1e-3)); ax.set_aspect('equal')
        ax.set_xlabel("solver's own estimate with its safety factors, dB", fontsize=9, color=SOFT); ax.set_ylabel('true error against dense LU, dB', fontsize=9, color=SOFT)
        ax.set_title('{:,} random scenes at default settings'.format(len(fuzz)), loc='left', fontsize=11, color=INK, fontweight='bold')
        ax.grid(color=GRID, linewidth=.6); style(ax)
        fig.savefig(RESULTS/'random.png', dpi=160); plt.close(fig)

    sweep = load_sweep()
    if sweep:
        names = list(dict.fromkeys(r['case'] for r in sweep))
        fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
        for case in names:
            rows = sorted((r for r in sweep if r['case'] == case), key=lambda r: r['tolerance'])
            x = [r['tolerance'] for r in rows]
            for ax, y in zip(axes, ([error(r) for r in rows], [r['peak_mib'] for r in rows], [r['seconds'] for r in rows])):
                ax.plot(x, y, color=COLORS['skeleton'], linewidth=1.6, alpha=.75, marker='o', markersize=4)
            for ax, key in zip(axes[1:], ('peak_mib', 'seconds')):
                ax.annotate(' '+case, (x[0], rows[0][key]), fontsize=8, color=INK, va='center')
        for ax, title in zip(axes, ('Largest error, dB (one line per case)', 'Peak memory, MiB (one thread)', 'Wall time, s (one thread)')):
            ax.set_xscale('log'); ax.invert_xaxis(); ax.grid(color=GRID, linewidth=.6); style(ax)
            ax.set_title(title, loc='left', fontsize=11, color=INK, fontweight='bold'); ax.set_xlabel('interpolation tolerance', fontsize=9, color=SOFT)
        axes[0].set_yscale('log'); axes[0].axhline(1e-4, color=INK, linewidth=1)
        axes[0].annotate('target', (1e-4, 1.3e-4), fontsize=9, color=INK)
        for ax in axes[1:]:
            ax.set_ylim(0); ax.set_xlim(right=1e-12)
        fig.savefig(RESULTS/'tolerance.png', dpi=160); plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--charts', action='store_true')
    p.add_argument('--results', type=Path, default=RESULTS, help='folder with the .jsonl files (default: those of the study)')
    a = p.parse_args()
    RESULTS = a.results
    tables()
    if a.charts:
        charts()
