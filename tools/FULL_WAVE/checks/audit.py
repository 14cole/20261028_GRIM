"""Independently replay the principal field comparisons with only NumPy.

From tools/FULL_WAVE run python -m checks.audit. No native binaries are loaded.
--collect requires a completed baseline_family and family run in scratch.
"""
from argparse import ArgumentParser
import csv
import io
import json
import math
from pathlib import Path

import numpy as np


RESULTS = Path(__file__).resolve().parents[1] / 'results'
FAMILY = RESULTS / 'family_samples.npz'
SUMMARY = RESULTS / 'ACCEPTANCE.md'
DETAIL = RESULTS / 'audit_scores.csv'
METRICS = ('looks', 'above_floor', 'pct_1dB', 'worst_dB', 'over_3dB',
           'weak_worst_dB', 'weak_over_3dB', 'relative_complex_peak')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def records(stem):
    rows = (RESULTS / (stem + '.jsonl')).read_text(encoding='utf8').splitlines()
    return [json.loads(x) for x in rows]


def collect_family():
    """One numeric record per experiment, in the order of family_auto.jsonl."""
    data = []
    for row in records('family_auto'):
        name, ghz = row['name'], row['ghz']
        with np.load(f'scratch/fixtures/{name}.npz', allow_pickle=False) as truth:
            angles = np.column_stack((truth['az'], truth['el']))
            control = truth['field'][:, list(truth['ghz']).index(ghz)]
        other = np.load(f'scratch/family-base-{name}-{ghz:g}.npy', allow_pickle=False)
        ours = np.load(row['save'], allow_pickle=False)
        data.append((name, ghz, angles, control, other, ours))
    names, frequencies, angles, reference, baseline, auto = zip(*data)
    arrays = dict(names=np.array(names, dtype='U32'), ghz=np.array(frequencies, dtype='<f8'),
                  az_el_deg=np.array(angles, dtype='<f8'), reference=np.array(reference, dtype='<c16'),
                  baseline=np.array(baseline, dtype='<c16'), auto=np.array(auto, dtype='<c16'))
    return arrays


def csv_fields(stem, keys=1, *, polar=False):
    """Read retained complex columns including the optional second cross channel."""
    groups = {}
    with (RESULTS / (stem + '.csv')).open(encoding='ascii', newline='') as raw:
        rows = csv.reader(raw)
        header = next(rows)
        for row in rows:
            require(len(row) == len(header), f'{stem} has a partial row')
            tag = row[0] if keys == 1 else tuple(row[:keys])
            angle = float(row[keys])
            values = row[keys + 1:]
            while values and not values[-1]:
                values.pop()
            require(len(values) in (4, 6, 8), f'{stem} {tag} has missing components')
            pairs = zip(map(float, values[::2]), map(float, values[1::2]))
            groups.setdefault(tag, []).append((angle, [complex(x, y) for x, y in pairs]))
    result = {}
    for key, samples in groups.items():
        angles, fields = zip(*samples)
        expected = np.linspace(0., 180., 145) if polar else np.arange(360.)
        require(np.array_equal(angles, expected), f'{stem} {key} has different angles')
        value = np.array(fields)
        require(np.isfinite(value).all(), f'{stem} {key} has invalid fields')
        result[key] = value
    return result


def independent(field, truth):
    """Score separate log magnitudes. Do not use any solver or report functions."""
    require(len(field) and len(field) == len(truth), 'Field length mismatch')
    a, b = field[:, :2], truth[:, :2]
    require(a.shape == b.shape and a.shape[1] == 2, 'Expected VV and HH')
    require(np.isfinite(field).all() and np.isfinite(truth).all(), 'Nonfinite field')
    peak = abs(b).max()
    require(peak > 0, 'Zero control requires an absolute test')
    band = abs(b) >= peak * .01
    def level(v):
        return 20 * np.log10(np.clip(np.abs(v) / peak, 1e-15, None))
    error = abs(level(a) - level(b))
    keep, low = error[band], error[~band]
    n1 = int(np.sum(keep <= 1.))
    return dict(looks=error.size, above_floor=keep.size, within_1dB=n1,
                pct_1dB=100. * n1 / keep.size, worst_dB=float(max(keep)),
                over_3dB=int(np.sum(keep > 3.)), weak_worst_dB=float(max(low, default=0.)),
                weak_over_3dB=int(np.sum(low > 3.)), relative_complex_peak=float(max(abs(a-b).flat) / peak),
                cross_m=float(abs(field[:, 2:]).max(initial=0.)))


def compare(subject, control):
    return (subject['pct_1dB'] >= control['pct_1dB'] and
            all(subject[k] <= control[k] for k in METRICS[3:]))


def audit():
    rows = {}
    def add(kind, key, label, ref, run, x, y, direct=True):
        index = kind, key, label, ref
        require(index not in rows, f'Duplicate {index}')
        stats = independent(x, y)
        if direct:
            for k in METRICS:
                require(math.isclose(stats[k], run[k], abs_tol=3e-10, rel_tol=5e-11),
                        f"{index} {k} recomputed {stats[k]} recorded {run[k]}")
        for k in ('seconds', 'peak_MiB'):
            require(0 < run[k] < math.inf, f'{index} missing measurements')
        rows[index] = dict(group=kind, subject=key, method=label, control=ref, checked=direct,
                           seconds=run['seconds'], peak_MiB=run['peak_MiB'], cpu=run['cpu'],
                           system=run['system'], workers=run['threads'], **stats)

    def family_rows(stem):
        data = records(stem)
        lookup = {(r['name'], r['ghz']):r for r in data}
        require(len(lookup) == len(data) == 19, f'{stem} incomplete')
        return lookup
    base, auto = family_rows('base_round'), family_rows('family_auto')
    with np.load(FAMILY, allow_pickle=False) as f:
        pairs = list(zip(f['names'].tolist(), f['ghz'].tolist()))
        require(len(pairs) == len(set(pairs)) and set(pairs) == set(base) == set(auto),
                'Wrong family case list')
        for item, count in [('az_el_deg', 2), ('reference', 2), ('baseline', 3), ('auto', 4)]:
            require(f[item].shape == (len(pairs), 724, count) and np.isfinite(f[item]).all(),
                    f'Bad family {item}')
        angles = np.column_stack((np.tile(np.arange(-90, 91), 4),
                                  np.repeat([0, 10, 20, 30], 181)))
        require(np.all(f['az_el_deg'] == angles), 'Fixture directions or ordering changed')
        ref, x, y = f['reference'], f['baseline'], f['auto']
        for i, (name, ghz) in enumerate(pairs):
            key = f'{name} {ghz:g}'
            add('family', key, 'first', 'fixture', base[name, ghz], x[i], ref[i])
            add('family', key, 'auto', 'fixture', auto[name, ghz], y[i], ref[i])

    profiles = csv_fields('compete_fields', 2, polar=True)
    for run in records('compete_pec') + records('compete_z'):
        key, label = run['key'], run['method']
        label = 'coarse' if label == 'reference' else label
        add('profiles', key, label, 'GHOST', run, profiles[key, label], profiles[key, 'reference'])

    matched = csv_fields('matched_fields', 2)
    current = csv_fields('current_fields')
    def metal(label, run, field):
        g = f"{run['ghz']:g}"
        y = matched[str(float(g)), 'reference']
        add('metal', g, label, 'original', run, field, y)
        if label != 'tight':
            add('metal', g, label, 'tight', run, field, current['tight-' + g], False)

    for run in records('matched'):
        label = 'first' if run['case'] == 'baseline' else 'early-' + run['method']
        metal(label, run, matched[str(float(run['ghz'])), run['method']])
    for stem in ['current_runs', 'current_tight', 'checked_runs']:
        if not (RESULTS / (stem + '.jsonl')).exists():
            require(stem == 'checked_runs', 'Missing current metal runs')
            continue
        for run in records(stem):
            if run['case'] == 'production':
                metal(run['tag'], run, current[run['tag'] + f"-{run['ghz']:g}"])
    if (RESULTS / 'delivery_runs.jsonl').exists():
        latest = csv_fields('delivery_fields')
        for run in records('delivery_runs'):
            require(run['case'] == 'production', 'Incomplete delivery timing')
            metal(run['tag'], run, latest[run['tag'] + f"-{run['ghz']:g}"])
    for version in ('revised', 'sharp'):
        if not (RESULTS / (version + '.jsonl')).exists():
            require(version == 'sharp', 'Missing second comparison')
            continue
        external = csv_fields(version + '_fields', 2)
        for stem in [version, version + '_scale']:
            if not (RESULTS / (stem + '.jsonl')).exists():
                continue
            for r in records(stem):
                if r['case'] != 'baseline':
                    continue
                tag = version if r['factor'] == 1 else version + f"-{r['factor']:g}"
                metal(tag, r, external[str(float(r['ghz'])), str(float(r['factor']))])

    loaded = csv_fields('loaded_fields')
    for stem in ('loaded_compare', 'loaded_revised', 'loaded_sharp'):
        if not (RESULTS / (stem + '.jsonl')).exists():
            require(stem != 'loaded_compare', 'Missing coated runs')
            continue
        for run in records(stem):
            if run['case'] in ('baseline', 'production'):
                label = Path(run['save']).stem.split('-')[1]
                name = 'first' if label == 'external' else label
                add('skin', '1.5', name, 'fine', run, loaded[label], loaded['fine'])
                if name != 'highRim':
                    add('skin', '1.5', name, 'highRim', run, loaded[label], loaded['highRim'], False)

    if (RESULTS/'intermediate_runs.jsonl').exists():
        fields = csv_fields('intermediate_fields',2)
        for row in records('intermediate_runs'):
            require(row['case']=='production' and row['ghz']==1.5,'Incomplete single-grid comparison')
            group,name = row['group'],row['tag']
            x = fields[group,name]
            if group=='metal':
                metal(name,row,x)
            else:
                require(group=='skin','Unexpected boundary condition')
                for key in ('fine','highRim'):
                    add(group,'1.5',name,key,row,x,loaded[key],key=='fine')

    big = csv_fields('large_pec')
    add('same mesh', '10', 'axial', 'direct', records('ax10')[0], big['axial'], big['direct'])
    return rows


def concise(value):
    return f'{value:.9g}' if isinstance(value, float) else str(value)


def render(rows):
    table = io.StringIO()
    w = csv.writer(table, lineterminator='\n')
    w.writerow(next(iter(rows.values())).keys())
    for row in rows.values():
        w.writerow(map(concise, row.values()))
    direct = [r for r in rows.values() if r['checked']]
    n = sum(r['looks'] for r in direct)
    cpu, = {r['cpu'] for r in rows.values()}
    require(all(r['system'] == 'linux' and r['workers'] == 4
                for r in rows.values() if r['method'] != 'coarse' or r['group'] != 'profiles'),
            'Mixed timing environments')
    lines = ['# Offline check of the headline comparisons', '',
        f'Rescored {n:,} complex VV and HH samples in {len(direct)} comparisons to their '
        f'original controls. All recorded counts, both maximum errors, percentage within 1 dB '
        'and peak-normalized complex error agree. '
        f'{len(rows)-len(direct)} additional comparisons reuse the same fields with a different '
        'control. See the [full table](audit_scores.csv), including cross-channel magnitudes '
        'where available. A zero in that column for a two-channel record only means that no '
        'other channels were supplied.', '',
        'Run `python -m checks.audit` in `tools/FULL_WAVE`. Only Python and NumPy are needed. '
        'It reads the real and imaginary components, takes separate logarithms for test and '
        'control amplitudes and checks the saved records before checking these tables. It '
        'neither imports the solver nor reruns a simulation. This establishes that the '
        'scores follow from the saved fields. Shared physical or numerical errors remain '
        'possible.', '',
        '## Independent geometry controls', '',
        'Count VV and HH separately. Band starts at −40 dB from each reference peak. The weak '
        'set contains all samples below that floor. For logarithms only, clamp each magnitude '
        'at 10⁻¹⁵ times peak. ΔF is the largest absolute complex difference relative to the '
        'peak. The family and profile examples have series or GHOST controls. First is the '
        'initial external implementation, also labeled external for profiles. These multi-run totals describe the archived '
        'solver versions. See [family](FAMILY.md) and [profiles](COMPETE.md) for versions, '
        'commands, mesh choices, timing and per-body exceptions.', '',
        '| Group | Method | Runs | Band | ≤1 dB | >3 | Max dB | Weak | Weak >3 | Max weak dB | ΔF |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for campaign, methods in [('family', ['first', 'auto']),
                              ('profiles', ['external', 'standard', 'graded', 'general'])]:
        for name in methods:
            a = [r for r in direct if r['group'] == campaign and r['method'] == name]
            def total(key):
                return sum(r[key] for r in a)
            def worst(key):
                return max(r[key] for r in a)
            band = total('above_floor')
            lines.append(f"| {campaign} | {name} | {len(a)} | {band:,} | {total('within_1dB'):,} | "
                         f"{total('over_3dB')} | {worst('worst_dB'):.4f} | {total('looks')-band:,} | "
                         f"{total('weak_over_3dB')} | {worst('weak_worst_dB'):.4f} | "
                         f"{worst('relative_complex_peak'):.4g} |")
    lines += ['', '## Metal and impedance finned body', '',
        f'Linux x64 on {cpu}, four-core quota with four BLAS and native workers. Wall '
        'seconds include meshing and solving 360 monostatic directions. MiB is peak process '
        'RSS. Host load varied. Concurrent work included lower-priority volume sweeps '
        'and development tests during the later comparator runs. The metal controls are '
        'original and tight. The surface impedance controls are fine and highRim. **None '
        'is an independent truth.** Each pair uses the same 100 inch geometry and distinct '
        'mesh settings. Changes in weak returns can be much larger than the target, even '
        'between controls. For individual angles and reruns see [first](MATCHED.md), '
        '[revised](REVISED.md), [current](CURRENT.md) and [impedance](LOADED.md).', '',
        'Show the less favorable score across controls for each statistic. This can combine '
        'different controls in one row. For each external default also find the fastest '
        'FULL_WAVE setting with at least as high a fraction within 1 dB and no larger '
        'worst error, count over 3 dB, weak maximum, weak count over 3 dB or ΔF. '
        'Check those six comparisons separately against **both** controls. Settings '
        'are chosen after measuring the fields, so this is a retrospective comparison.', '',
        '| Model | GHz | Run | s | MiB | ≤1 dB | >3 | Max dB | Weak >3 | Max weak dB | ΔF |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    if any(row['method'] == 'delivery' for row in rows.values()):
        lines.insert(-3, 'See [the retimed public settings](DELIVERY.md) for the final comparison.')
        lines.insert(-3, '')
    if any(row['method']=='short' and row['group']=='metal' for row in rows.values()):
        lines.insert(-3, 'See [the single-grid study](INTERMEDIATE.md) for the additional 1.5 GHz meshes.')
        lines.insert(-3, '')
    if any(row['method'] == 'sharp' for row in rows.values()):
        lines.insert(-3, 'See [the third pin](SHARP.md) for Sharp.')
        lines.insert(-3, '')
    matches = []
    for group, ghz_range, controls, candidates in [
            ('metal', ('1.5', '3', '4'), ('original', 'tight'),
             ('default', 'lean', 'coarse', 'checked', 'edge', 'splitRim', 'short')),
            ('skin', ('1.5',), ('fine', 'highRim'),
             ('default', 'rim', 'denseRim', 'splitRim', 'edge', 'short'))]:
        for g in ghz_range:
            common = {}
            for label in ('first', 'revised', 'sharp', *candidates):
                if (group, g, label, controls[0]) not in rows:
                    continue
                a, b = [rows[group, g, label, ref] for ref in controls]
                common[label] = a, b
                def worst(key):
                    return max(a[key], b[key])
                lines.append(f"| {group} | {g} | {label} | {a['seconds']:.2f} | {a['peak_MiB']:.1f} | "
                             f"{min(a['pct_1dB'], b['pct_1dB']):.2f}% | {worst('over_3dB')} | "
                             f"{worst('worst_dB'):.4f} | {worst('weak_over_3dB')} | "
                             f"{worst('weak_worst_dB'):.4f} | {worst('relative_complex_peak'):.4g} |")
            for label in ('first', 'revised', 'sharp'):
                if label not in common:
                    continue
                eligible = [common[k][0] for k in candidates if k in common and
                            all(compare(x, y) for x, y in zip(common[k], common[label]))]
                ext = common[label][0]
                result = '– | – | –'
                if eligible:
                    best = min(eligible, key=lambda r:r['seconds'])
                    result = (f"{best['method']} | {ext['seconds'] / best['seconds']:.2f}× | "
                              f"{ext['peak_MiB'] / best['peak_MiB']:.2f}×")
                matches.append(f'| {group} | {g} | {label} | {result} |')
    lines += ['', 'Ratios divide external time and memory by the matched FULL_WAVE values. '
              'A dash means no setting in the preceding table met all six comparisons for '
              'both controls.', '',
              '| Model | GHz | External | FULL_WAVE | Time | Memory |',
              '|:---|---:|:---|:---|---:|---:|', *matches, '']
    big = rows['same mesh', '10', 'axial', 'direct']
    lines += ['## Larger mesh', '',
        f"The [10 GHz metal check](LARGE_PEC.md) compares two solution methods on the *same* "
        f"mesh. The largest change is {big['worst_dB']:.5g} dB in band and "
        f"{big['weak_worst_dB']:.5g} dB below. Agreement in linear algebra gives no bound on "
        'the spatial error.', '',
        '## Rebuild the evidence', '',
        'Run each linked report’s reproduction steps, retaining the raw fields under '
        '`scratch` during collection. For `family_samples.npz` use `python -m checks.audit '
        '--collect --write` after both [family runs](FAMILY.md#reproduce). Its numeric arrays '
        'are indexed by run, look and channel. The angle pairs are azimuth and elevation in '
        'degrees. Reference has VV, HH. Baseline adds a reciprocal cross channel. Auto adds '
        'VH and HV. Use `np.load(..., allow_pickle=False)`. To rebuild only these two report '
        'files from the retained amplitudes, run `python -m checks.audit --write`.', '']
    return '\n'.join(lines), table.getvalue()


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--collect', action='store_true', help='Store the original fixture and family fields')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='Rebuild the summary and detail after replay')
    mode.add_argument('--check', action='store_true', help='Require the checked-in reports to agree (default)')
    args = p.parse_args()
    if args.collect:
        np.savez_compressed(FAMILY, **collect_family())
    rows = audit()
    for path, data in zip((SUMMARY, DETAIL), render(rows)):
        if args.write:
            path.write_text(data, encoding='utf8', newline='\n')
        else:
            require(path.read_text(encoding='utf8') == data, f'Stale report {path.name}')
    print(f'Checked {len(rows)} comparisons, including {sum(r["checked"] for r in rows.values())} '
          'direct matches to the timing records.')


if __name__ == '__main__':
    main()
