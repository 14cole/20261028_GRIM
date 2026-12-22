"""Tables (markdown, on stdout) and charts of the results in ``results/``.

    python report.py [--charts]

``results/matrix.jsonl`` and ``results/sweep.jsonl`` (methods skeleton@TOL)
come from matrix.py, and ``results/random.jsonl`` from fuzz.py.
"""
import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE/'results'
NAMES = {'dense': 'Dense LU', 'hmatrix': 'H-matrix (default)', 'hmatrix-loosened': 'H-matrix, loosened',
         'hmatrix-single': 'H-matrix, single precision', 'skeleton': 'Skeleton'}
COLORS = {'dense': '#9aa3ad', 'hmatrix': '#f47230', 'hmatrix-loosened': '#00b894', 'hmatrix-single': '#f2a600',
          'skeleton': '#257de0'}
INK, SOFT, GRID = '#1f2933', '#5f6b7a', '#e4e8ec'


def load(name):
    path = RESULTS/name
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def load_sweep():
    return [dict(r, tolerance=float(r['label'].split('@')[1])) for r in load('sweep.jsonl') if not r.get('failure')]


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
    return out


def error(row, key='db_60'):
    e = row.get('error')
    return max(v[key] for v in e.values()) if e else None


def tables():
    data = best(load('matrix.jsonl'))
    for threads in sorted({t for _, t in data}, reverse=True):
        print('\n### %d thread%s\n' % (threads, 's' if threads > 1 else ''))
        print('| case | unknowns | '+' | '.join('%s: MiB / s / dB' % NAMES[m] for m in NAMES)+' | RAM against default | time against default |')
        print('|---|---:|'+'---:|'*(len(NAMES)+2))
        for (case, t), row in sorted(data.items(), key=lambda x: next(iter(x[1].values()))['dofs']):
            if t != threads:
                continue
            cells = []
            for m in NAMES:
                r = row.get(m)
                e = r and error(r)
                cells.append('–' if r is None else '%.0f / %.0f / %s' % (
                    r['peak_mib'], r['seconds'], 'reference' if e is None else '%.0e' % e))
            ratio = [row['hmatrix'][k]/row['skeleton'][k] if 'hmatrix' in row and 'skeleton' in row else np.nan
                     for k in ('peak_mib', 'seconds')]
            print('| %s | %d | %s | %.1f× less | %.1f× less |' % (case, next(iter(row.values()))['dofs'], ' | '.join(cells), *ratio))
    print('\n### CPU seconds\n')
    print('| case | threads | '+' | '.join(NAMES.values())+' |')
    print('|---|---:|'+'---:|'*len(NAMES))
    for (case, t), row in sorted(data.items(), key=lambda x: (-x[0][1], next(iter(x[1].values()))['dofs'])):
        print('| %s | %d | %s |' % (case, t, ' | '.join('%.0f' % row[m]['cpu_seconds'] if m in row else '–' for m in NAMES)))
    sweep = load_sweep()
    if sweep:
        tolerances = sorted({r['tolerance'] for r in sweep}, reverse=True)
        for title, value in (('Largest error in dB within 60 dB of the peak', lambda r: '%.0e' % error(r)),
                             ('Peak MiB', lambda r: '%.0f' % r['peak_mib'])):
            print('\n### %s, by tolerance\n' % title)
            print('| case | '+' | '.join('%.0e' % t for t in tolerances)+' |'); print('|---|'+'---:|'*len(tolerances))
            for case in dict.fromkeys(r['case'] for r in sweep):
                rows = {r['tolerance']: r for r in sweep if r['case'] == case}
                print('| %s | %s |' % (case, ' | '.join(value(rows[t]) if t in rows else '–' for t in tolerances)))
    fuzz = load('random.jsonl')
    if fuzz:
        print('\n### Random problems at default settings\n')
        print('| family | scenes | compared with dense LU | served by the skeleton solver | median error, dB | 99 % | largest | above 1e-4 dB |')
        print('|---|---:|---:|---:|---:|---:|---:|---:|')
        families = {'bodies of all kinds': (0, 10000), 'arrays of small bodies': (10000, 20000),
                    'uneven panels': (20000, 30000), 'walls about one panel thick': (30000, 10**9)}
        rows_of = {name: [r for r in fuzz if low <= r['seed'] < high and r['frequency'] == 1] for name, (low, high) in families.items()}
        rows_of['near a resonance (seed 150)'] = [r for r in fuzz if r['frequency'] != 1]
        for name, rows in rows_of.items():
            use = [max(r['error_db']) for r in rows if r.get('backend') == 'cpu_skeleton' and 'error_db' in r]
            if rows:
                print('| %s | %d | %d | %d | %.0e | %.0e | %.0e | %d |' % (name, len(rows), sum('error_db' in r for r in rows),
                      sum(r.get('backend') == 'cpu_skeleton' for r in rows), np.median(use), np.quantile(use, .99), max(use),
                      sum(e > 1e-4 for e in use)))


def style(ax):
    for side in ('top', 'right', 'left'):
        ax.spines[side].set_visible(False)
    ax.spines['bottom'].set_color(GRID)
    ax.tick_params(length=0, colors=SOFT, labelsize=9)
    ax.set_axisbelow(True)


def bars(ax, data, cases, key, title, unit):
    methods = list(NAMES)
    height = .155
    for i, m in enumerate(methods):
        for j, case in enumerate(cases):
            r = data[case].get(m)
            if r is None:
                continue
            y = j+(i-2)*(height+.015)
            ax.barh(y, r[key], height, color=COLORS[m], label=NAMES[m] if case == cases[0] else None)
            if m in ('skeleton', 'hmatrix'):
                ax.annotate(' {:,.0f}'.format(r[key]), (r[key], y), va='center', fontsize=8, color=INK)
    ax.set_yticks(range(len(cases)), ['%s\n%s unknowns' % (c, '{:,}'.format(next(iter(data[c].values()))['dofs'])) for c in cases])
    ax.tick_params(axis='y', labelcolor=INK)
    ax.invert_yaxis()
    ax.set_xscale('log')
    ax.xaxis.set_major_formatter(lambda x, _: '{:,.0f}'.format(x))
    ax.grid(axis='x', color=GRID, linewidth=.8)
    ax.set_title(title, loc='left', fontsize=11, color=INK, fontweight='bold')
    ax.set_xlabel(unit+' (logarithmic)', fontsize=9, color=SOFT)
    style(ax)


def charts():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    data = {c: row for (c, t), row in best(load('matrix.jsonl')).items() if t == 4}
    cases = [c for c in sorted(data, key=lambda c: -next(iter(data[c].values()))['dofs']) if 'skeleton' in data[c]]
    fig, axes = plt.subplots(1, 2, figsize=(12, .74*len(cases)+1.6), sharey=True, constrained_layout=True)
    bars(axes[0], data, cases, 'peak_mib', 'Peak memory of the process', 'MiB')
    bars(axes[1], data, cases, 'seconds', 'Wall time, 4 threads', 'seconds')
    handles, labels = axes[0].get_legend_handles_labels()
    order = [labels.index(NAMES[m]) for m in NAMES if NAMES[m] in labels]
    fig.legend([handles[i] for i in order], [labels[i] for i in order], loc='outside upper left', ncols=4, frameon=False, fontsize=9)
    fig.savefig(RESULTS/'cost.png', dpi=160); plt.close(fig)

    fuzz = [r for r in load('random.jsonl') if r.get('backend') == 'cpu_skeleton' and 'error_db' in r]
    if fuzz:
        error_ = np.maximum([max(r['error_db']) for r in fuzz], 1e-11)
        estimate = np.maximum([max(max(v) for v in r['estimate_db']) for r in fuzz], 1e-11)
        fig, ax = plt.subplots(figsize=(6.4, 5.2), constrained_layout=True)
        ax.scatter(estimate, error_, s=16, color=COLORS['skeleton'], alpha=.55, linewidths=0)
        ax.axhline(1e-4, color=INK, linewidth=1); ax.axvline(1e-5, color=SOFT, linewidth=1, linestyle=(0, (4, 3)))
        ax.annotate('target: 1e-4 dB', (1.3e-11, 1.25e-4), fontsize=9, color=INK)
        ax.annotate('estimate at which\na solve is repeated', (8e-6, 2e-11), fontsize=9, color=SOFT, ha='right')
        ax.plot([1e-11, 1e-3], [1e-11, 1e-3], color=GRID, linewidth=1, zorder=0)
        ax.set(xscale='log', yscale='log', xlim=(1e-11, 1e-3), ylim=(1e-11, 1e-3))
        ax.set_xlabel("solver's own estimate, dB", fontsize=9, color=SOFT); ax.set_ylabel('true error against dense LU, dB', fontsize=9, color=SOFT)
        ax.set_title('%d random scenes at default settings' % len(fuzz), loc='left', fontsize=11, color=INK, fontweight='bold')
        ax.grid(color=GRID, linewidth=.6); style(ax)
        fig.savefig(RESULTS/'random.png', dpi=160); plt.close(fig)

    sweep = load_sweep()
    if sweep:
        names = list(dict.fromkeys(r['case'] for r in sweep))
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), constrained_layout=True)
        for case in names:
            rows = sorted((r for r in sweep if r['case'] == case), key=lambda r: r['tolerance'])
            x = [r['tolerance'] for r in rows]
            for ax, y in zip(axes, ([error(r) for r in rows], [r['peak_mib'] for r in rows])):
                ax.plot(x, y, color=COLORS['skeleton'], linewidth=1.6, alpha=.75, marker='o', markersize=4)
            axes[1].annotate(' '+case, (x[0], rows[0]['peak_mib']), fontsize=8, color=INK, va='center')
        for ax, title in zip(axes, ('Largest error, dB (one line per case)', 'Peak memory, MiB (one thread)')):
            ax.set_xscale('log'); ax.invert_xaxis(); ax.grid(color=GRID, linewidth=.6); style(ax)
            ax.set_title(title, loc='left', fontsize=11, color=INK, fontweight='bold'); ax.set_xlabel('interpolation tolerance', fontsize=9, color=SOFT)
        axes[0].set_yscale('log'); axes[0].axhline(1e-4, color=INK, linewidth=1)
        axes[0].annotate('target', (1e-4, 1.3e-4), fontsize=9, color=INK)
        axes[1].set_ylim(0); axes[1].set_xlim(right=2e-12)
        fig.savefig(RESULTS/'tolerance.png', dpi=160); plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--charts', action='store_true')
    a = p.parse_args()
    tables()
    if a.charts:
        charts()
