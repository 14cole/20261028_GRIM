"""Timing table: ttab.py OUTDIR"""
import glob, json, os, sys, collections, statistics as st
rows = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'time_*.json'))):
    c, e, k = os.path.basename(f)[5:-5].rsplit('_', 2); d = json.load(open(f))
    if d['error']: print('ERR', f, d['error'][:100]); continue
    rows[c, e].append(d)
print('| case | config | runs | seconds (each) | median s | peak MiB | forecast MiB | inv rank | far rank | op MB | inv MB | factorizations | kernel evals (M) |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for (c, e), v in sorted(rows.items(), key=lambda t: (t[0][0], ['main', 'standard', 'contact', 'weighted', 'both'].index(t[0][1]))):
    print('| %s | %s | %d | %s | %.1f | %s | %.0f | %s | %s | %.0f | %.0f | %s | %.1f |' % (c, e, len(v), ' '.join('%.1f' % d['seconds'] for d in v), st.median(d['seconds'] for d in v),
          '/'.join('%.0f' % d['peak_mib'] for d in v), v[0]['forecast_peak_mib'], '/'.join(sorted({str(d['inverse_max_rank']) for d in v})), v[0]['far_max_rank'], v[0]['operator_bytes']/1e6, v[0]['inverse_bytes']/1e6,
          '/'.join(sorted({str(d['factorizations']) for d in v})), v[0]['coefficients']/1e6))
