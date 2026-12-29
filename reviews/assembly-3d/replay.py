"""Replay stored complex samples with Python 3.11, optionally through GRIM."""
import argparse
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def read_csv(name):
    with (HERE / name).open(newline='') as f:
        return list(csv.DictReader(f))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def dbsm(field):
    return 10 * math.log10(4 * math.pi * abs(field)**2)


def classify(predicted, reference):
    errors = [p - r for p, r in zip(predicted, reference)]
    changes = [abs(x[-1] - x[-2]) for x in (predicted, reference)]
    miss = abs(errors[-1]) > 3
    if (any((abs(x) > 3) != miss for x in errors)
            or any(abs(x[-1] - x[0]) > 1 for x in (predicted, reference))
            or max(changes) > .5 or abs(abs(errors[-1])-3) <= sum(changes)):
        return 'unresolved'
    return 'miss' if miss else 'pass'


def build(sample, inputs):
    import sys
    import numpy as np
    sys.path.insert(0, str(HERE / 'scripts'))
    from bridge import run
    name = sample['model']
    data = dict(az=[sample['az']], el=[sample['el']], freq=[sample['MHz']/1000],
                models=np.array(json.dumps({name: sample['inputs']})))
    for key, vector in inputs.items():
        data[key] = np.array(vector).reshape(1, 1, 1, 3)
    with TemporaryDirectory() as temp:
        return run(Path(temp), data)[name].ravel()


def example(item, rebuild):
    names = item['inputs']
    require(item['model'].split('_', 1)[1] not in names, 'Joint field used in prediction')
    channel = ['VV', 'HH', 'VH'].index(item['pol'])
    predicted, reference = [], []
    for grid in item['grids']:
        inputs = {k: [complex(*pair) for pair in field] for k, field in grid['inputs'].items()}
        recorded = [complex(*pair) for pair in grid['assembly']]
        total = inputs[names[0]].copy()
        for a, b in zip(names[1::2], names[2::2], strict=True):
            for i in range(3):
                total[i] += inputs[a][i] - inputs[b][i]
        actual = build(item, inputs) if rebuild else recorded
        for v in (recorded, actual):
            require(max(abs(a-b) for a, b in zip(total, v, strict=True)) < 1e-12, item['model'])
        predicted.append(dbsm(actual[channel]))
        reference.append(dbsm(complex(*grid['joint'][channel])))
    print(item['model'], item['MHz'], 'MHz', item['az'], item['el'], item['pol'],
          f"{predicted[-1] - reference[-1]:+.5f} dB", classify(predicted, reference))


def counts():
    records = read_csv('checks/builds.csv')
    peak = max(float(r['max_abs_field_error_m']) for r in records)
    require(len(records) == 548 and peak < 1.03e-15, 'Build count or maximum residual changed')
    print(len(records), 'original builds, largest field residual', peak, 'm')
    rows = read_csv('results/by_geometry.csv')
    require(len(rows) == 450, 'Incomplete geometry table')
    for r in read_csv('results/common.csv'):
        if (r['gate'], r['inlet'], r['exhaust']) != ('999', 'both', 'both'):
            continue
        group = []
        for x in rows:
            family, method, panels, inlet, aft, mhz = x['values'].split()
            band = '150-450' if int(mhz) <= 450 else mhz
            if (family != 'thin' and panels != 'none' and inlet != 'none' and aft != 'flat'
                    and (band, method) == (r['band'], r['method'])):
                group.append(x)
        totals = [sum(int(x[k]) for x in group)
                  for k in ('n','supported_pass','supported_miss','uncertain','raw_misses')]
        require(totals == [int(r[k]) for k in ('looks','pass','miss','unresolved','raw_over3')],
                f"Counts disagree for {r['band']} {r['method']}")
        print(r['band'], r['method'], 'total, pass, miss, unresolved, raw misses', *totals)
    direct = next(r for r in read_csv('results/fourth.csv')
                  if r['model'] == 'single_wing_none_flat' and float(r['az']) == 58
                  and r['channel'] == 'VV')
    delta = float(direct['assembly_dBsm']) - float(direct['reference_dBsm'])
    require(math.isclose(delta, float(direct['error_dB'])), 'Fourth mesh mismatch')
    print('Direct fourth mesh at 58 deg VV', f'{delta:+.5f} dB')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build', action='store_true', help='Replay the selected fields through GRIM')
    args = cli.parse_args()
    counts()
    for sample in json.loads((HERE / 'results/examples.json').read_text()):
        example(sample, args.build)
