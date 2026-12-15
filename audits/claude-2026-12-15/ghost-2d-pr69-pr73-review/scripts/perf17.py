"""Full-solve timing table: pinned main against #71, #72 and the combined merge (fresh processes, 1 thread, alternated by repeat).
usage: perf17.py PERF_DIR OUT.json"""
import glob, json, os, sys, numpy as np
d, out = sys.argv[1:3]; D = {}
for p in sorted(glob.glob(d+'/*.json')):
    tag, tree = os.path.basename(p)[:-5].split('__'); case, rep = tag.rsplit('_', 1); j = json.load(open(p))
    st = j.get('stages') or {}
    D.setdefault(case, {}).setdefault(tree, []).append(dict(error=j.get('error'), wall=j.get('seconds'), cpu=j.get('cpu_seconds'), peak=j.get('peak_mib'), dofs=j.get('dofs'), sha=j.get('field_sha'),
        assembly=st.get('compressed_assembly', st.get('hmatrix_assembly')), ops=st.get('operators'), fact=st.get('factorization'), solve=st.get('linear_solve'), stages=st))
T = ('main', 'p71', 'p72', 'comb'); rows = {}
print('%-14s %6s | %-27s | %-27s | %-27s | %-27s | peak MiB main/comb | fields' % ('case', 'dofs', 'main wall s', '#71', '#72', 'combined'))
for case, v in D.items():
    r = {}; line = '%-14s %6s |' % (case, (v.get('main') or [{}])[0].get('dofs'))
    for t in T:
        runs = v.get(t, []); w = [x['wall'] for x in runs if x['wall']]; r[t] = dict(wall=w, min=min(w) if w else None, peak=[x['peak'] for x in runs], assembly=[x['assembly'] for x in runs], errors=[x['error'] for x in runs if x['error']])
        base = r['main']['min']
        line += ' %-27s |' % ('%s %s' % ('/'.join('%.1f' % x for x in w), '' if t == 'main' or not w or not base else '(%+.1f%%)' % (100*(min(w)/base-1))))
    shas = {t: {x['sha'] for x in v.get(t, []) if x.get('sha')} for t in T}
    same = all(len(s) == 1 for s in shas.values() if s) and len({next(iter(s)) for s in shas.values() if s}) == 1
    line += ' %s/%s | %s' % (round(np.median(r['main']['peak'])) if r['main']['peak'] else '', round(np.median(r['comb']['peak'])) if r['comb']['peak'] else '', 'identical' if same else 'see fields')
    r['identical_fields'] = same; rows[case] = r; print(line)
json.dump(rows, open(out, 'w'), indent=1)
