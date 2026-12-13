"""Large-scale table: stab.py OUTDIR [PREFIX]"""
import glob, json, os, sys, numpy as np
pre = sys.argv[2] if len(sys.argv) > 2 else 'scale_'; rows = []
for f in glob.glob(os.path.join(sys.argv[1], pre + '*.json')):
    c, s, e = os.path.basename(f)[len(pre):-5].rsplit('_', 2); rows.append((c, float(s[1:]), ['standard', 'contact', 'weighted', 'both'].index(e), e, json.load(open(f)), f))
print('| case | N | config | total s | assembly s | factor s | cond s | solve s | peak MiB | forecast MiB | inv rank | far rank | op MB | inv MB | evals/N^2 | sampled BE | fact. | fallbacks | field diff vs standard |\n' + '|---|' * 1 + '---|' * 18)
ref = {}
for c, s, _, e, d, f in sorted(rows, key=lambda t: t[:3]):
    if d['error']: print('| %s | x%s | %s | ERROR %s |' % (c, s, e, d['error'][:200])); continue
    st = d['stages']; z = np.load(f[:-5] + '.npz')['fields'] if os.path.exists(f[:-5] + '.npz') else None
    if e == 'standard': ref[c, s] = z
    diff = '-' if e == 'standard' or z is None or ref.get((c, s)) is None else '%.1e' % (np.max(abs(z - ref[c, s]))/np.max(abs(ref[c, s])))
    cf = [x for x in (d.get('coefficient_fraction') or []) if x is not None]
    print('| %s | %d | %s | %.0f | %.0f | %.0f | %.0f | %.0f | %.0f | %.0f | %s | %s | %.0f | %.0f | %.3f | %.1e | %s | %s | %s |' % (c, d['dofs'], e, d['seconds'], st.get('hmatrix_assembly', 0), st.get('factorization', 0),
          st.get('condition_estimation', 0), st.get('linear_solve', 0), d['peak_mib'], d['forecast_peak_mib'], d['inverse_max_rank'], d['far_max_rank'], d['operator_bytes']/1e6, d['inverse_bytes']/1e6, max(cf) if cf else 0,
          d['sampled_backward_error'], d['factorizations'], d['dense_fallbacks'], diff))
