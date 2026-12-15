"""Recompute the headline numbers of the Windows evidence (branch benchmarks/ghost-2d-windows-pr63) from its CSV tables only.
usage: python3 -I winev.py RESULTS_DIR OUT.json   (reads data, runs none of the evidence scripts)"""
import csv, json, sys, statistics as st
d, out = sys.argv[1:3]
def rows(n): return list(csv.DictReader(open('%s/%s.csv' % (d, n), newline='')))
t = rows('timings'); tel = rows('telemetry'); ret = rows('retries'); aud = rows('audit'); allr = rows('all_rows'); fc = rows('field_checks')
rep = {}
runs = ['A1', 'B1', 'B2', 'A2']
tot = {r: sum(float(x['seconds']) for x in t if x['run'] == r) for r in runs}; asm = {r: sum(float(x['assembly_s']) for x in t if x['run'] == r) for r in runs}
peak = {r: max(float(x['cumulative_peak_MiB']) for x in tel if x['run'] == r) for r in runs}
A = (tot['A1']+tot['A2'])/2; B = (tot['B1']+tot['B2'])/2
rep['sum_of_frequency_seconds'] = tot; rep['assembly_seconds'] = asm; rep['peak_mib'] = peak
rep['mean_change_pct'] = dict(seconds=100*(B/A-1), assembly=100*((asm['B1']+asm['B2'])/(asm['A1']+asm['A2'])-1), peak=100*((peak['B1']+peak['B2'])/(peak['A1']+peak['A2'])-1))
rep['A_spread_pct'] = 100*abs(tot['A1']-tot['A2'])/A; rep['B_spread_pct'] = 100*abs(tot['B1']-tot['B2'])/B
rep['per_frequency_seconds'] = {g: {r: round(float(x['seconds']), 2) for x in t if x['GHz'] == g for r in [x['run']]} for g in sorted({x['GHz'] for x in t}, key=int)}
rep['B_faster_at_frequencies'] = sum(1 for g, v in rep['per_frequency_seconds'].items() if (v['B1']+v['B2']) < (v['A1']+v['A2']))
no8 = {r: tot[r]-float([x for x in t if x['run'] == r and x['GHz'] == '8'][0]['seconds']) for r in runs}
rep['mean_change_pct_without_8GHz'] = 100*((no8['B1']+no8['B2'])/(no8['A1']+no8['A2'])-1)
rep['no_cpu_intervals'] = [dict(run=x['run'], GHz=x['GHz'], no_cpu_s=float(x['no_cpu_s']), offset_s=float(x['offset_s']), unchanged_samples=x['unchanged_samples'], system_busy_s_during=x['system_busy_s_during'],
                                wall=float(x['wall_s']), cpu=float(x['sampled_cpu_s'])) for x in tel if float(x['no_cpu_s']) > 0.5]
rep['cpu_seconds_8GHz'] = {x['run']: float(x['sampled_cpu_s']) for x in tel if x['GHz'] == '8'}
rep['stage_8GHz'] = {x['run']: {k: round(float(x[k]), 2) for k in ('seconds', 'assembly_s', 'factorization_s', 'linear_solve_s', 'rhs_compression_s', 'hmatrix_assembly_s') if k in x} for x in t if x['GHz'] == '8'}
rep['retries'] = {}
for x in ret: rep['retries'].setdefault('%s GHz %s' % (x['GHz'], x['polarization']), {})[x['run']] = x['rejected_max_error']
rep['retries_identical_across_runs'] = all(len(set(v.values())) == 1 and len(v) == 4 for v in rep['retries'].values())
rep['field_checks'] = dict(rows=len(fc), columns=list(fc[0].keys()))
rep['audit'] = [dict(rev=x['revision'], proj=x['projection'], case=x['case'], degree=x['degree'], dofs=x['dofs'], equilibrated=float(x['equilibrated']), physical=float(x['physical']), VV=float(x['VV']), HH=float(x['HH']), fallback=x['fallback'], raw_hash=x['raw_hash'][:12]) for x in aud]
rep['audit_hash_equal_A_B'] = all(len({x['raw_hash'] for x in aud if (x['case'], x['projection'], x['degree']) == k}) == 1 for k in {(x['case'], x['projection'], x['degree']) for x in aud})
rep['all_rows_max_equilibrated'] = {}
for x in allr:
    k = '%s %s proj%s P%s' % (x['revision'], x['case'], x['projection'], x['degree']); rep['all_rows_max_equilibrated'][k] = max(rep['all_rows_max_equilibrated'].get(k, 0), float(x['equilibrated']))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep, indent=1))
