"""Compact, committable copy of a directory of audit JSONs. usage: slim.py DIR OUT.json [keepfields-prefixes,comma-separated]   (split into parts of about 600 kB)"""
import json, glob, os, sys
def short(v, n=400): return v if not isinstance(v, str) or len(v) <= n else v[:n]
out = []
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    j = json.load(open(f)); tag = os.path.basename(f)[:-5]; w = dict(tag=tag)
    for k in ('geo', 'freq', 'kw', 'error', 'dofs', 'backend', 'gate', 'condition', 'equilibrated', 'physical', 'columns', 'columns_over_1e12', 'dense_equilibrated', 'field', 'rA', 'rH', 'operator_term', 'forward', 'seconds', 'dense_seconds',
              'cpu_seconds', 'peak_mib', 'max_rank', 'retained_bytes', 'tolerance', 'sampled_backward_error', 'tightened', 'stages', 'factors', 'compressed', 'sweep', 'fallback', 'tiledefect', 'sample_check_values', 'variant', 'failcorr'):
        if k in j: w[k] = j[k]
    if j.get('error'): w['error'] = short(j['error']); w['trace'] = short(j.get('trace', ''), 600)
    w['warnings'] = [short(x, 200) for x in (j.get('warnings') or [])][:4]
    vw = j.get('variant_weights') or []
    if vw: w['variant_row_multiplier_max'] = max(x[1] for x in vw); w['variant_share_of_rows_at_cap'] = max(x[2] for x in vw)
    cs = []
    for c in j.get('checks') or []:
        c = dict(c); r = c.pop('resample', None)
        if r:
            for nm in ('tree', 'uniform'):
                for t, z in list(r[nm].items()):
                    if isinstance(z, dict): r[nm][t] = dict(triggered=sum(z['would_trigger']), missed_columns_mean=sum(z['missed'])/len(z['missed']), extra_columns_mean=sum(z['extra'])/len(z['extra']))
            c['resample'] = r
        cs.append(c)
    if cs: w['checks'] = cs
    if len(sys.argv) > 3 and any(tag.startswith(p) for p in sys.argv[3].split(',')):
        for k in ('field_values', 'reference_values'):
            if k in j: w[k] = j[k]
    out.append(w)
parts, cur, size = [], [], 0
for w in out:
    n = len(json.dumps(w, separators=(',', ':'), default=str))
    if cur and size + n > 600000: parts.append(cur); cur, size = [], 0
    cur.append(w); size += n
parts.append(cur)
for i, p in enumerate(parts):
    name = sys.argv[2] if len(parts) == 1 else sys.argv[2].replace('.json', '_part%d.json' % (i+1))
    json.dump(p, open(name, 'w'), indent=None, separators=(',', ':'), default=str); print(name, len(p), os.path.getsize(name))
