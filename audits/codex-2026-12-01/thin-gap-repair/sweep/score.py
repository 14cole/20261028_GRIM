"""Compare the 995 isolated pair results against the archived independent reference."""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np


def load(path):
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


def block_metrics(a, b, lengths):
    a, b = a.reshape(2, -1), b.reshape(2, -1)
    norm = np.linalg.norm(b, axis=1)
    diff = np.abs(a - b)
    block_error = np.linalg.norm(diff, axis=1)
    floor = np.finfo(float).eps * max(1., lengths[0] * lengths[1])
    # Predeclared K floor (PLAN.md). An empty zero block with exact
    # agreement contributes no componentwise errors.
    scale = norm.copy()
    if norm[1] < floor:
        scale[1] = norm[0] / max(lengths)
    relative = np.divide(block_error, scale, out=np.zeros(2), where=scale != 0)
    if np.any((scale == 0) & (block_error != 0)):
        raise ValueError('Nonzero error in a zero block')
    moments = [diff[j, mask] / np.abs(b[j, mask]) for j in range(2)
               for mask in (np.abs(b[j]) > 1e-6 * norm[j],)]
    return relative, moments


def score(evidence, directory, kernel):
    fx = load(evidence / 'fixtures.npz')
    ref = load(evidence / 'ref.npz')
    old = load(evidence / 'allpair_native_single.npz')
    stock = load(evidence / 'stock_native_single.npz')
    new = load(directory / f'candidate_{kernel}_single.npz')
    msgs = json.loads((directory / f'candidate_{kernel}_single.msg.json').read_text())
    converged = np.all(np.isfinite(ref['spread']) & (ref['spread'] <= 1e-11), axis=1)
    tallies = Counter()
    statuses = {'all': Counter(), 'qualified': Counter(), 'outside': Counter()}
    breakdown = Counter()
    max_block = np.zeros(2)
    max_moment = np.zeros(2)
    max_block_case = np.full(2, -1)
    max_moment_case = np.full(2, -1)
    archived_allpair_change = np.zeros(2)
    refusals = []
    anomalies = []
    long_failures = []
    for i, st in enumerate(new['status']):
        degree = int(fx['degree'][i]) + 1
        lengths = [float(np.linalg.norm(fx[p + '1'][i] - fx[p + '0'][i])) for p in ('o', 's')]
        kl = abs(complex(fx['k'][i])) * max(lengths)
        valid = kl <= 3.
        for group in ('all', 'qualified' if valid else 'outside'):
            statuses[group][int(st)] += 1

        if fx['kL'][i] == 30. and old['status'][i] == 1 and converged[i]:
            historical, _ = block_metrics(old['res'][i, :, :degree, :degree],
                                          ref['ref'][i, :, :degree, :degree], lengths)
            if np.any(historical > 1e-8):
                long_failures.append([i, int(st)])
        if not valid:
            if fx['kL'][i] == 30:
                breakdown['nominal_30'] += 1
            elif fx['lossy'][i]:
                breakdown['lossy_short'] += 1
            else:
                breakdown['rounded_above_3_short'] += 1
            if st != 2 or 'requires |k|L <= 3' not in msgs.get(str(i), ''):
                anomalies.append(['length_gate', i])
            continue
        if old['status'][i] != st:
            anomalies.append(['in_domain_result_status_changed_from_allpair', i])
        if st == 2:
            refusals.append(i)
            continue
        if st != 1 or not converged[i]:
            anomalies.append(['unexpected_or_unscored', i])
            continue
        a = new['res'][i, :, :degree, :degree]
        b = ref['ref'][i, :, :degree, :degree]
        if not np.isfinite(a).all():
            anomalies.append(['nonfinite', i])
            continue
        relative, moments = block_metrics(a, b, lengths)
        if np.any(relative > 1e-8):
            anomalies.append(['block_error', i])
        max_block_case[relative > max_block] = i
        max_block = np.maximum(max_block, relative)
        worst = np.array([m.max(initial=0) for m in moments])
        if np.any(worst > 1e-8):
            anomalies.append(['moment_error', i])
        max_moment_case[worst > max_moment] = i
        max_moment = np.maximum(max_moment, worst)
        tallies['reference_checked'] += 1
        tallies['moments'] += sum(len(m) for m in moments)
        old_blocks = old['res'][i, :, :degree, :degree]
        change, _ = block_metrics(a, old_blocks, lengths)
        archived_allpair_change = np.maximum(archived_allpair_change, change)
        tallies['matches_archived_allpair_exactly'] += int(np.array_equal(a, old_blocks))
        tallies['stock_did_not_return'] += int(stock['status'][i] != 1)

    return dict(kernel=kernel, status_by_electrical_length=statuses, outside_split=breakdown,
                counts=tallies, max_relative_block_error=max_block.tolist(),
                max_relative_block_case=max_block_case.tolist(),
                max_relative_moment_error=max_moment.tolist(), max_relative_moment_case=max_moment_case.tolist(),
                max_block_difference_from_archived_allpair=archived_allpair_change.tolist(),
                qualified_refusals=refusals, archived_long_failures_and_new_status=long_failures,
                anomalies=anomalies)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path, help='original guard-review/results')
    parser.add_argument('results', type=Path)
    parser.add_argument('kernels', choices=['native', 'numpy'], nargs='+')
    args = parser.parse_args()
    summaries = {k: score(args.evidence, args.results, k) for k in args.kernels}
    for kernel in args.kernels:
        batch_path = args.results / f'candidate_{kernel}_batch.npz'
        if batch_path.exists():
            single = load(args.results / f'candidate_{kernel}_single.npz')
            batch = load(batch_path)
            returned = single['status'] == 1
            per_pair = []
            for i in np.flatnonzero(returned & (batch['status'] == 1)):
                diff = np.abs(batch['res'][i] - single['res'][i])
                per_pair.append(float(np.nanmax(diff)))
            summaries[kernel]['shuffled_batches'] = dict(
                returned_single=int(returned.sum()), returned_again=len(per_pair),
                max_absolute_difference=max(per_pair), identical=int(np.sum(np.asarray(per_pair) == 0.)))
    if len(summaries) == 2:
        n, p = [load(args.results / f'candidate_{k}_single.npz') for k in ('native', 'numpy')]
        mask = (n['status'] == 1) & (p['status'] == 1)
        equal = ((n['res'][mask] == p['res'][mask]) |
                 (np.isnan(n['res'][mask]) & np.isnan(p['res'][mask]))).all(axis=(1, 2, 3))
        summaries['cross_kernel'] = dict(same_status=int(np.sum(n['status'] == p['status'])),
                                          both_returned=int(mask.sum()), identical=int(equal.sum()))
    print(json.dumps(summaries, indent=2))
