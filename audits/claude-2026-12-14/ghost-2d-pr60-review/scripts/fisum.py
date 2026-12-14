"""Summarise fault-injection runs. usage: fisum.py FIDIR PREFIX[,PREFIX...] [by=stage|kind|mag|stagekind] [csv=FILE]
 detection layer: projection | sampled_rows | checksum | prototype | none
 outcome: recovered (accurate result after a rejection) | aborted (run ended with an error) | ignored (rejection raised, result still returned, inaccurate)
          | silent (no rejection, inaccurate result) | harmless (no rejection, result within 1e-9 of dense LU) | not_applied"""
import sys, json, glob, os, collections, csv
d = sys.argv[1]; prefixes = sys.argv[2].split(','); opt = dict(a.split('=', 1) for a in sys.argv[3:]); by = opt.get('by', 'stagekind'); LIMIT = 1e-9
def classify(r):
    rej = r.get('rejections') or []; err = r.get('error'); inj = r.get('inj') or {}; sp = r.get('spike')
    fe = r.get('field_error') or {}; worst = max(fe.values()) if fe else None
    if inj and not inj.get('applied'): return 'none', 'not_applied', worst
    layer = 'none'
    for msg in rej:
        if 'projection' in msg: layer = 'projection'; break
        if 'Prototype' in msg: layer = 'prototype'; break
        if 'ampled' in msg: layer = 'sampled_rows'; break
        if 'factors changed' in msg: layer = 'checksum'; break
        layer = 'other:' + msg[:30]
    if err and 'Prototype' in err: layer = 'prototype'
    if err: return layer if layer != 'none' else 'error', 'aborted', worst
    if worst is None: return layer, 'no_field', worst
    if layer == 'none': return layer, ('silent' if worst > LIMIT else 'harmless'), worst
    return layer, ('recovered' if worst <= LIMIT else 'ignored'), worst
rows = []
for prefix in prefixes:
    for f in sorted(glob.glob(os.path.join(d, prefix + '*.json'))):
        try: r = json.load(open(f))
        except Exception: continue
        tag = os.path.basename(f)[:-5].split('_'); camp, case, cfg, stage, kind, mag, seed = tag[:7]
        layer, outcome, worst = classify(r); inj = r.get('inj') or {}
        rows.append(dict(campaign=camp, case=case, cfg=cfg, stage=stage, kind=kind, mag=mag, seed='_'.join(tag[6:]), layer=layer, outcome=outcome, field_error=worst, fallback=';'.join(x for x in (r.get('fallback') or []) if x)[:80],
                         operators=';'.join(str(x) for x in (r.get('operators') or [])), list_rows=inj.get('m'), list_columns=inj.get('w'), list_rank=inj.get('rank'), delta=inj.get('delta'), where=inj.get('where'), seconds=r.get('seconds'), error=(r.get('error') or '')[:90]))
if 'csv' in opt:
    with open(opt['csv'], 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
keyf = dict(stage=lambda r: (r['case'], r['stage']), kind=lambda r: (r['kind'],), mag=lambda r: (r['stage'], r['kind'], '%8s' % r['mag']), stagekind=lambda r: (r['case'], r['stage'], r['kind'], r['mag']), stageonly=lambda r: (r['stage'],))[by]
groups = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows: groups[keyf(r)][r['cfg']].append(r)
def cell(rs):
    c = collections.Counter(f"{r['layer']}/{r['outcome']}" for r in rs); bad = [r['field_error'] for r in rs if r['outcome'] in ('silent', 'ignored') and r['field_error'] is not None]
    s = '  '.join(f'{k}:{v}' for k, v in sorted(c.items()))
    return s + (f'   [worst accepted field error {max(bad):.1e}]' if bad else '')
order = sorted(groups, key=lambda k: tuple(float(x) if x.strip().replace('e-', '').replace('.', '').isdigit() else x for x in k)) if by != 'mag' else sorted(groups, key=lambda k: (k[0], k[1], float(k[2])))
for k in order:
    print(' '.join(str(x).strip() for x in k))
    for cfg in ('main', 'off', 'on'):
        if groups[k].get(cfg): print(f'    {cfg:5s} n={len(groups[k][cfg]):3d}  {cell(groups[k][cfg])}')
# totals: silently wrong or ignored
tot = collections.defaultdict(collections.Counter)
for r in rows: tot[r['cfg']][r['outcome']] += 1
print('TOTAL', {c: dict(v) for c, v in tot.items()})
