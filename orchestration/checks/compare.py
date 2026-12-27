#!/usr/bin/env python3
"""Set the results of two checkouts side by side.

    python compare.py BASE_RESULTS CANDIDATE_RESULTS [--report report.md]

Exit status 1 means something got worse: a test or probe that passed on the
base fails or is missing on the candidate, or a recorded result disappeared.
Changed numbers are listed, not judged. Each one needs an explanation.
"""
import argparse
import json
import pathlib

import numpy as np

SAME, ROUNDING, CHANGED = 'identical', 'rounding', 'changed'


def difference(a, b, rounding=1e-9):
    """Classify two arrays and describe the largest difference against the base's peak."""
    if a.shape != b.shape:
        return CHANGED, f'shape {a.shape} became {b.shape}'
    if a.dtype.kind == 'b' or b.dtype.kind == 'b':
        moved = int(np.count_nonzero(a != b))
        return (SAME, '') if not moved else (CHANGED, f'{moved} of {a.size} flags differ')
    if np.array_equal(a, b, equal_nan=True):
        return SAME, ''
    fa, fb = np.isfinite(a), np.isfinite(b)
    both = fa & fb
    odd = int(np.count_nonzero(fa != fb))
    if not odd:
        rest = ~both
        odd = int(np.count_nonzero(~((a[rest] == b[rest]) | (np.isnan(a[rest]) & np.isnan(b[rest])))))
    gap = np.abs(a[both] - b[both])
    worst = float(gap.max()) if gap.size else 0.0
    peak = float(np.abs(a[both]).max()) if gap.size else 0.0
    ratio = worst / peak if peak else (np.inf if worst else 0.0)
    if not odd and ratio <= rounding:
        return ROUNDING, f'{ratio:.1e} of peak'
    text = f'largest change {worst:.4g}, which is {ratio:.2%} of the peak {peak:.4g}'
    if gap.size > 1:
        text += f'; {int(np.count_nonzero(gap > rounding * peak))} of {a.size} values moved'
    if a.size == 1 and both.all():
        text = f'{a.reshape(-1)[0]:.6g} became {b.reshape(-1)[0]:.6g}'
    if odd:
        text += f'; {odd} values gained or lost a finite number'
    return CHANGED, text


def read(folder, kind):
    return {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((folder / kind).glob('*.json'))}


def read_tests(folder):
    """The tests of each file. run.py writes a second suite's file of the same name as NAME-SUITE.json."""
    found = {}
    for name, tests in read(folder, 'tests').items():
        mine = found.setdefault(name.split('-')[0], {})
        for test, outcome in tests.items():
            mine[test if test not in mine else f'{test} ({name})'] = outcome
    return found


def compare(base, cand):
    worse, notes, better = [], [], []
    a, b = read_tests(base), read_tests(cand)
    ran = sum(len(v) for v in b.values())
    for name, tests in a.items():
        for test, was in tests.items():
            now = b.get(name, {}).get(test)
            if was['state'] == 'ok' and now is None:
                worse.append(f'test gone: {test}')
            elif was['state'] == 'ok' and now['state'] != 'ok':
                worse.append(f"test now {now['state']}: {test}\n{now.get('detail', '')[-700:]}")
            elif now and was['state'] in ('failed', 'error') and now['state'] == 'ok':
                better.append(f'test now passes: {test}')
    for name, tests in b.items():
        for test, now in tests.items():
            if test not in a.get(name, {}) and now['state'] in ('failed', 'error', 'unexpected success'):
                worse.append(f"new test {now['state']}: {test}\n{now.get('detail', '')[-700:]}")
    for path in sorted((cand / 'tests').glob('*.log')):
        if not path.with_suffix('.json').exists():
            worse.append(f'test file did not finish: {path.stem}\n{path.read_text(encoding="utf-8")[-700:]}')
    fresh = sum(len(set(v) - set(a.get(n, {}))) for n, v in b.items())
    skipped = sum(t['state'] == 'skipped' for v in b.values() for t in v.values())
    counts = {'tests': ran, 'new tests': fresh, 'skipped': skipped}

    a, b = read(base, 'probes'), read(cand, 'probes')
    tally = {SAME: 0, ROUNDING: 0, CHANGED: 0}
    moved = []
    for name, was in a.items():
        now = b.get(name)
        if now is None:
            log = cand / 'probes' / f'{name}.log'
            worse.append(f'probe did not finish: {name}\n{log.read_text(encoding="utf-8")[-900:] if log.exists() else ""}')
            continue
        old = {(p['where'], p['error']) for p in was['problems']}
        for p in now['problems']:
            if (p['where'], p['error']) not in old:
                worse.append(f"{name}: {p['where']}: {p['error']}\n{p.get('trace', '')[-900:]}")
        for where, error in sorted(old - {(p['where'], p['error']) for p in now['problems']}):
            better.append(f'{name}: no longer fails: {where}: {error}')
        for item in sorted(set(now['warnings']) - set(was['warnings'])):
            notes.append(f'{name}: new warning: {item}')
        for item in [d for d in now['dialogs'] if d not in was['dialogs']]:
            notes.append(f'{name}: new message to the user: {item}')
        for item in [d for d in was['dialogs'] if d not in now['dialogs']]:
            notes.append(f'{name}: message no longer shown: {item}')
        for key in sorted(set(was['texts']) | set(now['texts'])):
            x, y = was['texts'].get(key), now['texts'].get(key)
            if x is None:
                notes.append(f'{name}: new text {key}: {y[:200]!r}')
            elif y is None:
                worse.append(f'{name}: text {key} is gone')
            elif x != y:
                notes.append(f'{name}: text {key} changed\n    was {x[:300]!r}\n    now {y[:300]!r}')
        with np.load(base / 'probes' / f'{name}.npz') as p, np.load(cand / 'probes' / f'{name}.npz') as q:
            for key in p.files:
                if key not in q.files:
                    worse.append(f'{name}: result {key} is gone')
                    continue
                state, text = difference(p[key], q[key])
                tally[state] += 1
                if state == CHANGED:
                    moved.append(f'{name}: {key}: {text}')
            for key in q.files:
                if key not in p.files:
                    notes.append(f'{name}: new result {key}')
    return worse, moved, notes, better, counts, tally


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('base', type=pathlib.Path)
    parser.add_argument('candidate', type=pathlib.Path)
    parser.add_argument('--report', type=pathlib.Path)
    args = parser.parse_args()
    worse, moved, notes, better, counts, tally = compare(args.base, args.candidate)
    lines = [f"{counts['tests']} tests ({counts['new tests']} new, {counts['skipped']} skipped). "
             f"Recorded results: {tally[SAME]} identical, {tally[ROUNDING]} equal to rounding, {tally[CHANGED]} changed.", '']
    for title, items in (('Worse than the base', worse), ('Changed numbers, each needs an explanation', moved),
                         ('Changed texts and messages', notes), ('Better than the base', better)):
        if items:
            lines += [f'## {title} ({len(items)})', ''] + [f'- {i}' for i in items] + ['']
    text = '\n'.join(lines)
    print(text)
    if args.report:
        args.report.write_text(text, encoding='utf-8')
    return 1 if worse else 0


if __name__ == '__main__':
    raise SystemExit(main())
