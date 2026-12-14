"""Summarise the re-review fault-injection runs. usage: fisum2.py FIDIR PREFIXES [csv=FILE] [by=stage|stagekind|case]
 outcome:  not_applied | stopped_integrity (OperatorIntegrityError ended the run) | stopped_reject / stopped_other (another error ended it)
           | recovered_integrity (CRC raised, accurate result returned after rebuild/replay) | recovered_reject (HMatrixRejected raised, accurate result)
           | IGNORED (a check raised, an inaccurate result was still returned) | SILENT (nothing raised, inaccurate result) | harmless (nothing raised, result within LIMIT)
 LIMIT: field error against dense LU above max(1e-9, 20 x the clean compressed run's error)."""
import sys, json, glob, os, collections, csv
d = sys.argv[1]; prefixes = sys.argv[2].split(','); opt = dict(a.split('=', 1) for a in sys.argv[3:]); by = opt.get('by', 'stage'); LIMIT = 1e-9
def classify(r):
    rej = r.get('rejections') or []; integ = r.get('integrity') or []; err = r.get('error'); inj = r.get('inj') or {}
    fe = r.get('field_error') or {}; worst = max(fe.values()) if fe else None
    if inj and not inj.get('applied'): return 'not_applied', worst
    if err:
        if 'OperatorIntegrityError' in err: return 'stopped_integrity', worst
        if 'Rejected' in err: return 'stopped_reject', worst
        return 'stopped_other', worst
    if worst is None: return 'no_field', worst
    bad = not (worst <= LIMIT)
    if integ: return ('IGNORED' if bad else 'recovered_integrity'), worst
    if rej: return ('IGNORED' if bad else 'recovered_reject'), worst
    return ('SILENT' if bad else 'harmless'), worst
rows = []
for prefix in prefixes:
    for f in sorted(glob.glob(os.path.join(d, prefix + '*.json'))):
        try: r = json.load(open(f))
        except Exception: continue
        tag = os.path.basename(f)[:-5].split('_'); camp, case, cfg, stage, kind, mag = tag[:6]; rest = '_'.join(tag[6:])
        outcome, worst = classify(r); inj = r.get('inj') or {}; sel = r.get('selection') or {}
        rows.append(dict(campaign=camp, case=case, cfg=cfg, stage=stage, kind=kind, mag=mag, variant=rest, outcome=outcome, field_error=worst, where=inj.get('where'), applied=inj.get('applied'),
                         error=(r.get('error') or '')[:150], integrity=';'.join(dict.fromkeys(r.get('integrity') or []))[:200], rejections=';'.join(dict.fromkeys(r.get('rejections') or []))[:160],
                         backend=r.get('backend'), operators=';'.join(str(x) for x in (r.get('operators') or [])), selected=sel.get('selected'), failed_attempts=len(sel.get('failed_attempts') or []),
                         factorizations=str(r.get('factorizations')), refinements=str(r.get('refinements')), gmres=str(r.get('gmres')), upgrade=';'.join((u or {}).get('reason', 'accepted' if (u or {}).get('accepted') else '') if u else '' for u in (r.get('upgrade') or [])),
                         seconds=r.get('seconds'), peak_mib=r.get('peak_mib'), warnings=' | '.join(r.get('warnings') or [])[:300], file=os.path.basename(f)))
if 'csv' in opt and rows:
    with open(opt['csv'], 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
keyf = dict(stage=lambda r: (r['campaign'], r['stage']), stagekind=lambda r: (r['campaign'], r['case'], r['stage'], r['kind']), case=lambda r: (r['campaign'], r['case'], r['stage']), variant=lambda r: (r['campaign'], r['case'], r['stage'], r['kind'], r['mag'], r['variant']))[by]
groups = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows: groups[keyf(r)][r['cfg']].append(r)
for k in sorted(groups):
    print(' '.join(k))
    for cfg in ('old', 'noff', 'non'):
        rs = groups[k].get(cfg)
        if not rs: continue
        c = collections.Counter(r['outcome'] for r in rs); bad = [r['field_error'] for r in rs if r['outcome'] in ('SILENT', 'IGNORED') and r['field_error'] is not None]
        ok = [r['field_error'] for r in rs if r['outcome'].startswith('recovered') and r['field_error'] is not None]
        print(f'    {cfg:5s} n={len(rs):3d}  ' + '  '.join(f'{a}:{b}' for a, b in sorted(c.items())) + (f'   [worst accepted {max(bad):.1e}]' if bad else '') + (f'   [worst recovered {max(ok):.1e}]' if ok else ''))
tot = collections.defaultdict(collections.Counter)
for r in rows: tot[r['cfg']][r['outcome']] += 1
print('TOTAL', {c: dict(v) for c, v in tot.items()})
