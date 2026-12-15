"""Summarize the four airfoil sweep runs (B1 A1 A2 B2). usage: swsum.py SWEEP_DIR OUT.json"""
import json, sys, os
import numpy as np
d, out = sys.argv[1:3]; runs = [r for r in ('B1', 'A1', 'A2', 'B2') if os.path.exists('%s/%s/run.json' % (d, r))]
J = {r: json.load(open('%s/%s/run.json' % (d, r))) for r in runs}; rep = dict(order=runs, runs={}, frequencies={}, retries={}, idle={})
for r in runs:
    j = J[r]; st = [x['stages'] for x in j['rows']]
    rep['runs'][r] = dict(wall=j['wall_seconds'], peak_mib=j['peak_mib'], cpu=j['cpu_user']+j['cpu_system'], solve=sum(x['solve_seconds'] for x in j['rows']),
                          **{k: sum(s.get(k, 0.) for s in st) for k in ('hmatrix_assembly', 'compressed_assembly', 'factorization', 'linear_solve', 'rhs_compression', 'operators')})
    s = np.load('%s/%s/samples.npy' % (d, r)); dt = np.diff(s[:, 0]); dc = np.diff(s[:, 1])
    # longest stretch during which the process used less than 0.2 CPU seconds per second
    idle = dc < .2*dt; best = cur = 0.; where = None
    for i, flag in enumerate(idle):
        cur = cur + dt[i] if flag else 0.
        if cur > best: best, where = cur, s[i, 0]
    rep['idle'][r] = dict(longest_low_cpu_seconds=float(best), at_seconds=None if where is None else float(where), largest_sample_gap=float(dt.max()), samples=len(s))
    for x in j['rows']:
        g = '%g' % x['ghz']; f = rep['frequencies'].setdefault(g, dict(dofs=x['dofs'], seconds={}, assembly={}, peak={}, sha={}))
        f['seconds'][r] = round(x['solve_seconds'], 2); f['assembly'][r] = round(x['stages'].get('hmatrix_assembly', 0.), 2); f['peak'][r] = round(x['peak_mib'], 1); f['sha'][r] = x['sha']
        for pol, lst in (x.get('rhs') or {}).items():
            for q in lst:
                if q.get('fallback_batches'):
                    rep['retries'].setdefault('%s GHz %s' % (g, pol), {})[r] = dict(columns=q.get('fallback_columns'), rejected=q.get('max_reconstructed_backward_error'), suspended=q.get('auto_suspended'))
for g, f in rep['frequencies'].items():
    f['bitwise_identical'] = all(f['sha'][r] == f['sha'][runs[0]] for r in runs); f['sha'] = {k: v[:16] for k, v in f['sha'][runs[0]].items()}
rep['all_fields_bitwise_identical'] = all(f['bitwise_identical'] for f in rep['frequencies'].values())
rep['complex_values_per_run'] = sum(len(np.load('%s/%s/f%02d.npz' % (d, runs[0], int(float(g))))['fields']) for g in rep['frequencies'])
if len(runs) == 4:
    m = lambda k, a, b: (rep['runs'][a][k]+rep['runs'][b][k])/2
    rep['change_pct_B_vs_A'] = {k: 100*(m(k, 'B1', 'B2')/m(k, 'A1', 'A2')-1) for k in ('wall', 'hmatrix_assembly', 'factorization', 'linear_solve', 'rhs_compression', 'peak_mib', 'cpu')}
    rep['spread_pct'] = dict(A=100*abs(rep['runs']['A1']['wall']-rep['runs']['A2']['wall'])/m('wall', 'A1', 'A2'), B=100*abs(rep['runs']['B1']['wall']-rep['runs']['B2']['wall'])/m('wall', 'B1', 'B2'))
    rep['pairs_pct'] = dict(first_pair_B1_vs_A1=100*(rep['runs']['B1']['wall']/rep['runs']['A1']['wall']-1), second_pair_B2_vs_A2=100*(rep['runs']['B2']['wall']/rep['runs']['A2']['wall']-1))
    rep['retries_identical_across_runs'] = all(len(v) == 4 and len({json.dumps(x, sort_keys=True) for x in v.values()}) == 1 for v in rep['retries'].values())
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep, indent=1))
