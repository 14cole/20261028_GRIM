# Benchmark summary: usage bs.py BENCH_DIR OUT.json   (files CASE.TREE.rN.json written by rq.py with dense=0 bench=1)
import json, sys, glob, os, statistics as st
d, out = sys.argv[1:3]; rec = {}
for f in sorted(glob.glob(os.path.join(d, '*.json'))):
    case, tree, rep = os.path.basename(f)[:-5].rsplit('.', 2); j = json.load(open(f))
    if j.get('error'): print('ERROR', f, j['error']); continue
    s = j.get('stages') or {}; comp = j.get('compressed') or []; fac = j.get('factors') or []; sw = [x or {} for x in (j.get('sweep') or [])]
    inv = []
    for p in (j.get('inverse') or []):
        for q in (p if isinstance(p, list) else [p]):
            if isinstance(q, dict): inv.append(q.get('bytes') or 0)
    rec.setdefault(case, {}).setdefault(tree, []).append(dict(wall=j['seconds'], cpu=(j.get('cpu_seconds') or {}).get('compressed'), peak=j['peak_mib'],
        assembly=s.get('compressed_assembly', 0), factorization=s.get('factorization', 0), solve=s.get('linear_solve', 0), rhs=s.get('rhs_compression', 0), condition=s.get('condition_estimation', 0),
        operator_mb=sum(c.get('retained_bytes') or 0 for c in comp)/1e6, inverse_mb=sum(inv)/1e6, max_rank=max([c.get('max_rank') or 0 for c in comp] or [0]),
        coefficients=sum(c.get('geometry_coefficients') or 0 for c in comp), solved=sum(x.get('solved_columns', 0) for x in sw), fallbacks=sum(x.get('fallback_batches', 0) for x in sw),
        support_qr=sum(x.get('support_qr_attempts', 0) for x in sw), restarts=sum(x.get('support_restarts', 0)+x.get('basis_restarts', 0) for x in sw),
        refinement_steps=sum(x.get('refinement_steps') or 0 for x in fac), unknowns=j.get('dofs'), backend=j.get('backend'), fallback=j.get('fallback')))
summary = {}
for case, trees in rec.items():
    summary[case] = {}
    for tree, runs in trees.items():
        m = {k: (st.median([r[k] for r in runs]) if isinstance(runs[0][k], (int, float)) else runs[0][k]) for k in runs[0]}
        m['reps'] = len(runs); m['wall_min'] = min(r['wall'] for r in runs); m['wall_max'] = max(r['wall'] for r in runs); m['cpu_min'] = min(r['cpu'] for r in runs); summary[case][tree] = m
json.dump(dict(runs=rec, median=summary), open(out, 'w'), indent=1)
P = lambda a, b: '%+5.1f%%' % (100*(a/b-1)) if b else '   n/a'
print('%-13s %5s | %-21s | %-21s | %-17s | %-23s | stage chk-base s: asm fact solve rhs | opMB invMB rank | solved b/q/c | refine b/c' % ('case', 'n', 'wall med b / q / c', 'cpu min b / q / c', 'chk vs base med,min', 'peak MiB b/q/c'))
for case, t in summary.items():
    b, q, c = t.get('base'), t.get('qr'), t.get('chk')
    if not b or not c: continue
    q = q or {k: float('nan') for k in b}
    print('%-13s %5s | %6.2f %6.2f %6.2f  | %6.2f %6.2f %6.2f  | %s %s | %5.0f %5.0f %5.0f | %+.2f %+.2f %+.2f %+.2f | %.0f/%.0f %.0f/%.0f %s/%s | %s/%s/%s | %s/%s | spread b %.1f%% c %.1f%%' % (case, b['unknowns'], b['wall'], q['wall'], c['wall'], b['cpu_min'], q.get('cpu_min', float('nan')), c['cpu_min'],
        P(c['wall'], b['wall']), P(c['cpu_min'], b['cpu_min']), b['peak'], q['peak'], c['peak'], c['assembly']-b['assembly'], c['factorization']-b['factorization'], c['solve']-b['solve'], c['rhs']-b['rhs'],
        b['operator_mb'], c['operator_mb'], b['inverse_mb'], c['inverse_mb'], b['max_rank'], c['max_rank'], b['solved'], q.get('solved'), c['solved'], b['refinement_steps'], c['refinement_steps'], 100*(b['wall_max']/b['wall_min']-1), 100*(c['wall_max']/c['wall_min']-1)))
