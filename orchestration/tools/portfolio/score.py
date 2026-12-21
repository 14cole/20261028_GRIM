"""Strict offline verifier for the native P1 equivalence panel. Standard library only."""
import csv
import gzip
import io
import json
import math
import re
import sys
from pathlib import Path
from statistics import median
from shapes import CASES, FAMILIES, FREQ


def need(ok, text):
    if not ok:
        raise ValueError(text)


def valid(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def fingerprint(h):
    return isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h)


def compare(rows, checks):
    need(len(rows) == 6*len(CASES) and len(checks) == len(CASES), 'incomplete run')
    pairs = {key: [] for key in CASES}
    for r in range(3):
        for i in range(len(CASES)):
            k = (i+5*r) % len(CASES)
            key = CASES[k]
            at = 2*(len(CASES)*r+i)
            x, y = rows[at:at+2]
            if (k+r) % 2:
                x, y = y, x
            for arm, item in [('base', x), ('trial', y)]:
                need((item['repeat'], item['case'], item['arm']) == (r, key, arm), 'pair order')
                for val in (item['wall'], item['peak'], item['stages']['operators'],
                            item['stages']['factorization']):
                    need(valid(val) and val > 0, 'invalid timer or memory')
            pairs[key].append((x, y))
    records = []
    for key, case in zip(CASES, checks):
        need(set(case) == {'base', 'trial', 'ref'}, 'missing arm')
        b, t, ref = [case[a] for a in ('base', 'trial', 'ref')]
        need([b['arm'], t['arm'], ref['arm']] == ['base','trial','ref'], 'audit arms')
        need(len(b['meshes']) >= 2 and fingerprint(b['meshes'][0]), 'mesh coverage')
        for x in [item for pair in pairs[key] for item in pair] + [b,t,ref]:
            need(x['case'] == key and x['GHz'] == FREQ[key], 'case or frequency drift')
            need(x['backend'] == 'cpu' and x['n'] == b['n'] > 0, 'unexpected size or backend')
            need(fingerprint(x['scene']) and x['scene'] == b['scene'], 'geometry drift')
            need(x['passed'] is True and valid(x['cond']) and 0 < x['cond'] <= 1e6, 'quality gate')
            need(fingerprint(x['digest']) and (x is ref or x['digest'] == b['digest']), 'field drift')
        for x in [b,t,ref]:
            # Automatic can request the same mesh during planning and solving.
            need(len(x['meshes']) >= 2 and all(m == b['meshes'][0] for m in x['meshes']),
                 'different mesh')
            need([a['shape'] for a in x['batches']] == [[b['n'], n] for n in (256,105,256,105)],
                 'incomplete columns')
        need(b['batches'] == t['batches'], 'solution drift')
        phys = eq = field = db = phase = 0.
        for a, z in zip(b['batches'], ref['batches']):
            need(fingerprint(a['x']) and fingerprint(a['b']) and a['b'] == z['b'], 'RHS drift')
            for arm in ['base', 'trial']:
                p, e, pc, ec = z[arm]
                need(valid(p) and valid(e) and pc == ec == 0 and max(p, e) <= 1e-12, 'residual')
                phys, eq = max(phys, p), max(eq, e)
        for item in [b,t]:
            a = item['accuracy']
            need(len(a['field']) == 2 and all(map(valid, a['field']+[a['phase'],a['db'],a['null']])),
                 'nonfinite accuracy')
            need(a['misses'] == 0 and max(a['field']) <= 1e-10, 'field comparison')
            field, db, phase = max(field, *a['field']), max(db, a['db']), max(phase, a['phase'])
        calls = sum(t['calls'].values())
        need(calls > 0, 'candidate inactive')
        family = next(f for f, ks in FAMILIES.items() if key in ks)
        values = dict(family=family, case=key, n=b['n'], GHz=FREQ[key], calls=calls,
                      physical=phys, equilibrated=eq, field=field, dB=db, degrees=phase,
                      below80=t['accuracy']['low'], condition=b['cond'])
        for label, get in [('wall',lambda x:x['wall']), ('assembly',lambda x:x['stages']['operators']),
                           ('factor',lambda x:x['stages']['factorization']), ('rss',lambda x:x['peak'])]:
            data = [(get(x),get(y)) for x,y in pairs[key]]
            ratios = [(y/x-1)*100 for x,y in data]
            values[label+'_base'] = median(x for x,y in data)
            values[label+'_trial'] = median(y for x,y in data)
            values[label+'_pct'] = median(ratios)
            if label == 'wall':
                values.update(wins=sum(x<0 for x in ratios), best=min(ratios), worst=max(ratios))
        records.append(values)
    return records


def summary(values):
    need([r['case'] for r in values] == CASES, 'incomplete set')
    def families(data, metric):
        return {f: median(r[metric] for r in data if r['family'] == f) for f in FAMILIES}
    def score(data, metric='wall_pct'):
        return median(families(data, metric).values())
    def without(name):
        return [r for r in values if r['case'] != name]
    d = families(values, 'wall_pct')
    return dict(family_wall_pct=d, median_wall_pct=score(values),
                median_rss_pct=score(values, 'rss_pct'), median_assembly_pct=score(values, 'assembly_pct'),
                no_foil_pct=score(without('foil')), second_cases_pct=score(values[1::2]),
                leave_one_family_out={f:median(v for k,v in d.items() if k != f) for f in d},
                family_wins=sum(v < 0 for v in d.values()),
                case_wins=sum(r['wall_pct'] < 0 for r in values), pair_wins=sum(r['wins'] for r in values),
                worst_wall=max((r['wall_pct'],r['case']) for r in values),
                worst_memory=max((r['rss_pct'],r['case']) for r in values),
                max_errors={k:max(r[k] for r in values) for k in ('physical','equilibrated','field','dB','degrees')},
                below80=sum(r['below80'] for r in values))


def run(root, write):
    def read(name):
        with gzip.open(root/name) as f:
            return [json.loads(line) for line in f]
    values = compare(read('time.gz'), read('audit.gz'))
    target = io.StringIO()
    writer = csv.DictWriter(target, fieldnames=list(values[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(values)
    stats = json.dumps(summary(values), indent=2, allow_nan=False)+'\n'
    for name, content in [('cases.csv',target.getvalue()), ('scores.json',stats)]:
        if write:
            with (root/name).open('x', encoding='utf-8', newline='') as f:
                f.write(content)
        else:
            need((root/name).read_text(encoding='utf-8') == content, name+' mismatch')
    print(stats)


if __name__ == '__main__':
    run(Path(sys.argv[1]), sys.argv[2:] == ['--write'])
