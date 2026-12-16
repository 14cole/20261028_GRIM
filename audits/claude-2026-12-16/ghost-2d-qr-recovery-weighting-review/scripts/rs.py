"""Reseeded sample-based decision rule: per run (worst batch per run), trigger rates. usage: rs.py DIR"""
import json, glob, os, sys
import numpy as np
agg = {}
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    n = os.path.basename(f)[:-5]; j = json.load(open(f))
    if j.get('error'): continue
    rr = [c['resample'] for c in j['checks'] if c.get('resample')]
    if not rr: continue
    miss = sum(r['misses'] for r in rr); peak = max(r['peak'] for r in rr); m = rr[0]['selections']
    out = dict(miss=miss, peak=peak, samples=rr[0]['samples'])
    for nm in ('tree', 'uniform'):
        for t in ('1e-12', '8e-13', '5e-13', '2.5e-13'):
            trig = np.any([r[nm][t]['would_trigger'] for r in rr], axis=0)          # run-level decision: any batch triggers
            out[nm+t] = int(trig.sum()); out[nm+t+'missedcols'] = float(np.sum([np.mean(r[nm][t]['missed']) for r in rr])); out[nm+t+'extracols'] = float(np.sum([np.mean(r[nm][t]['extra']) for r in rr]))
        out[nm+'ratio'] = [float(np.min([r[nm]['peak_estimate_over_truth'][0] for r in rr])), float(np.max([r[nm]['peak_estimate_over_truth'][2] for r in rr]))]
    agg[n] = out
    if miss or peak > 2.5e-13:
        print('%-16s miss %3d peak %.2e | tree trig@1e-12 %3d/%d @8e-13 %3d @5e-13 %3d (missed cols %.1f extra %.1f) est/true %.2f..%.2f | uniform @1e-12 %3d @5e-13 %3d est/true %.2f..%.2f' % (n, miss, peak, out['tree1e-12'], m, out['tree8e-13'], out['tree5e-13'], out['tree1e-12missedcols'], out['tree1e-12extracols'], *out['treeratio'], out['uniform1e-12'], out['uniform5e-13'], *out['uniformratio']))
for nm in ('tree', 'uniform'):
    for t in ('1e-12', '8e-13', '5e-13', '2.5e-13'):
        M = [a for a in agg.values() if a['miss']]; C = [a for a in agg.values() if not a['miss']]
        print('%s trigger %s: runs with audited misses %d: detection rate mean %.3f, min %.3f, runs always detected %d; clean runs %d: false-trigger rate mean %.4f, max %.3f, clean runs ever triggered %d' % (nm, t, len(M), np.mean([a[nm+t] for a in M])/128, min(a[nm+t] for a in M)/128, sum(a[nm+t] == 128 for a in M), len(C), np.mean([a[nm+t] for a in C])/128, max(a[nm+t] for a in C)/128, sum(a[nm+t] > 0 for a in C)))
json.dump(agg, open(sys.argv[1]+'/../resample_summary.json', 'w'), indent=1)
