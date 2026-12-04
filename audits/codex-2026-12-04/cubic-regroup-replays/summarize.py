"""Summarise every replay, including timeouts, and compare recorded stage evidence."""
import argparse
import collections
import itertools
import json
import re
from pathlib import Path

import numpy as np


def stable(record):
    volatile = {'stack', 'wall', 'peak_rss_mib'}
    return {k: v for k, v in record.items() if k not in volatile}


def compare(records_a, records_b):
    a = [stable(rec) for rec in records_a]
    b = [stable(rec) for rec in records_b]
    groups = sorted({entry['kind'] for entry in a + b})
    stage = {}
    first = None
    for i, (x, y) in enumerate(itertools.zip_longest(a, b)):
        if x != y:
            x, y = x or {}, y or {}
            keys = sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k))
            first = dict(index=i, a_kind=x.get('kind'), b_kind=y.get('kind'), differing_keys=keys,
                         a={k: x.get(k) for k in keys}, b={k: y.get(k) for k in keys})
            break
    for group in groups:
        xa = [r for r in a if r['kind'] == group]
        xb = [r for r in b if r['kind'] == group]
        mismatch = sum(x != y for x, y in itertools.zip_longest(xa, xb))
        stage[group] = dict(records_a=len(xa), records_b=len(xb), differing_records=mismatch)
    return dict(first_differing_record=first, by_kind=stage)


def read_trial(root, i, ref):
    path = root / f'cubic{i}.jsonl'
    records = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    metrics = dict(records=collections.Counter(x['kind'] for x in records),
                   returncode=int((root / f'rc{i}.txt').read_text()))
    assembled = [x for x in records if x['kind'] == 'before_assembly']
    metrics['assembled'] = assembled
    metrics['upgrade_decisions'] = [r for r in records if r['kind'] == 'upgrade']
    metrics['inverse_build'] = [r for r in records if r['kind'] == 'fresh_inverse']
    metrics['assembly_evidence'] = [r for r in records if r['kind'] == 'assembly']
    metrics['gmres_inputs'] = [r for r in records if r['kind'] == 'gmres']
    probe = [r for r in records if r['kind'] == 'probe_error']
    metrics['probe_history'] = [
        {k: r[k] for k in ('tol', 'trans', 'error')} for r in probe
    ]
    metrics['outcome'] = next((x for x in records if x['kind'] == 'outcome'),None)
    ext = (root / f'time{i}.txt').read_text()
    peak = re.search(r'Maximum resident set size \(kbytes\): (\d+)', ext)
    metrics['external_peak_gib'] = int(peak.group(1)) / 1048576 if peak else None
    field_path = root / f'cubic{i}.npz'
    fields = None
    if field_path.exists():
        with np.load(field_path) as arc:
            fields = {p: arc[p].copy() for p in ('TE', 'TM')}
        metrics['reference_error'] = {
            p: float(np.max(np.abs(fields[p] - ref[p]))/np.max(np.abs(ref[p])))
            for p in fields
        }
    return metrics, records, fields


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('results', type=Path)
    p.add_argument('reference', type=Path)
    p.add_argument('out', type=Path)
    a = p.parse_args()
    trials = {}
    with np.load(a.reference) as ref:
        for i in range(1,4):
            trials[i] = read_trial(a.results, i, ref)
    report = dict(trials={i: trial[0] for i, trial in trials.items()}, pairs={})
    for i, j in itertools.combinations(trials, 2):
        _, trace_a, field_a = trials[i]
        _, trace_b, field_b = trials[j]
        pair = compare(trace_a, trace_b)
        if field_a is not None and field_b is not None:
            pair['fields_identical_bytes'] = {p: field_a[p].tobytes() == field_b[p].tobytes() for p in field_a}
            pair['field_change_over_peak'] = {p: float(np.max(np.abs(field_a[p] - field_b[p]))/np.max(np.abs(field_a[p]))) for p in field_a}
        report['pairs'][f'{i}-{j}'] = pair
    a.out.write_text(json.dumps(report, indent=2) + '\n')
