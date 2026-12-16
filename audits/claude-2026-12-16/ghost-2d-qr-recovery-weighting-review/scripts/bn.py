"""Alternating benchmark summary (fresh process per run, order base rev rev base base rev). usage: bn.py DIR"""
import json, glob, os, sys
import numpy as np
g = {}
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    n = os.path.basename(f)[:-5]; case, tree, i = n.rsplit('_', 2); j = json.load(open(f))
    if j.get('error'): print('ERROR', n, j['error'][:80]); continue
    cm = j.get('compressed') or [{}]
    g.setdefault(case, {}).setdefault(tree, []).append((j['seconds'], sum(j['cpu_seconds'].values()), j['peak_mib'], sum(b or 0 for b in j.get('retained_bytes') or [])/2**20, sum((c.get('geometry_coefficients') or 0) for c in cm), int(i), j['dofs'], j['backend']))
out = {}
for case, d in g.items():
    if 'base' not in d or 'rev' not in d: continue
    b, r = np.array([x[:5] for x in d['base']]), np.array([x[:5] for x in d['rev']]); mb, mr = np.median(b, axis=0), np.median(r, axis=0)
    out[case] = dict(unknowns=d['base'][0][6], backend=d['base'][0][7], runs=[len(b), len(r)], base_wall=b[:, 0].tolist(), rev_wall=r[:, 0].tolist(), base_peak=b[:, 2].tolist(), rev_peak=r[:, 2].tolist(), base_median=mb.tolist(), rev_median=mr.tolist())
    print('%-10s n %5d %-14s runs %d+%d | wall %.2f [%.2f..%.2f] -> %.2f [%.2f..%.2f] s (%+.1f%%) | cpu %.2f -> %.2f | peak %.0f -> %.0f MiB (%+.1f%%) | retained %.1f -> %.1f MiB | coefficients %.4g -> %.4g' % (case, d['base'][0][6], d['base'][0][7], len(b), len(r),
        mb[0], b[:, 0].min(), b[:, 0].max(), mr[0], r[:, 0].min(), r[:, 0].max(), 100*(mr[0]/mb[0]-1), mb[1], mr[1], mb[2], mr[2], 100*(mr[2]/mb[2]-1), mb[3], mr[3], mb[4], mr[4]))
json.dump(out, open(sys.argv[1]+'/../bench_summary.json', 'w'), indent=1)
