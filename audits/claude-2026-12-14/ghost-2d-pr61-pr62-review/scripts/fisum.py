"""Summarize fault-injection runs. usage: fisum.py LIST OUTDIR [THRESH]  -> markdown on stdout, rows.jsonl next to it"""
import json, os, sys, collections, re
lst, out = sys.argv[1:3]; thr = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-9
rows = []
for line in open(lst):
    if not line.strip(): continue
    tag = line.split()[0]; p = f'{out}/{tag}.json'
    r = dict(tag=tag)
    if not os.path.exists(p):
        r['cls'] = 'NO_RESULT'; rows.append(r); continue
    d = json.load(open(p)); inj = d.get('inj') or {}; fe = d.get('field_error') or {}
    r.update(rev=d['root'], method=d['method'], stage=inj.get('stage'), target=inj.get('target'), kind=inj.get('kind'), mag=inj.get('mag'),
             applied=inj.get('applied'), error=d.get('error'), err=max(fe.values()) if fe else None, same=d.get('bit_identical_to_clean'),
             seconds=d.get('seconds'), peak=d.get('peak_mib'), left=d.get('left_in_tmpdir'), hinj=d.get('hinj'), sel=(d.get('selection') or {}),
             chain=d.get('chain'), warnings=d.get('warnings'), replay=d.get('replayfault'))
    if inj and not inj.get('applied'): c = 'not_applied'
    elif d.get('error'):
        c = 'stopped_integrity' if d['error'].startswith('OperatorIntegrityError') else 'stopped_other'
    elif r['err'] is None: c = 'no_reference'
    elif r['err'] >= thr: c = 'SILENT'
    else: c = 'clean_bitwise' if r['same'] else 'accepted_ok'
    r['cls'] = c; rows.append(r)
json.dump(rows, open(f'{out}/summary_rows.json', 'w'), indent=0)
grp = collections.defaultdict(lambda: collections.Counter()); worst = collections.defaultdict(float); msgs = collections.defaultdict(collections.Counter)
for r in rows:
    camp = r['tag'].split('_')[0]; case = r['tag'].split('_')[2] if len(r['tag'].split('_')) > 2 else ''
    key = (camp, r.get('rev'), case, r.get('stage'), r.get('target'))
    grp[key][r['cls']] += 1
    if r.get('err') is not None and r['cls'] in ('SILENT', 'accepted_ok'): worst[key] = max(worst[key], r['err'])
    if r.get('error'): msgs[key][re.sub(r'\(\d+, \d+\)', '(i, j)', r['error'])[:110]] += 1
cl = ['stopped_integrity', 'stopped_other', 'SILENT', 'accepted_ok', 'clean_bitwise', 'not_applied', 'NO_RESULT', 'no_reference']
print('| campaign | rev | case | stage | target | ' + ' | '.join(cl) + ' | worst accepted error | messages |'); print('|' + '---|'*(len(cl)+7))
for key in sorted(grp, key=lambda k: tuple(str(x) for x in k)):
    print('| ' + ' | '.join(str(x) for x in key) + ' | ' + ' | '.join(str(grp[key][c] or '') for c in cl) + f" | {worst[key]:.2e} | " + '; '.join(f'{n}x {m}' for m, n in msgs[key].most_common(3)) + ' |')
tot = collections.defaultdict(collections.Counter)
for r in rows: tot[(r['tag'].split('_')[0], r.get('rev'))][r['cls']] += 1
print('\nTotals:'); [print(k, dict(v)) for k, v in sorted(tot.items(), key=str)]
print('\nSILENT list:')
for r in rows:
    if r['cls'] == 'SILENT': print(' ', r['tag'], f"{r['err']:.3e}")
print('\nfiles left:', [(r['tag'], r['left']) for r in rows if r.get('left')])
