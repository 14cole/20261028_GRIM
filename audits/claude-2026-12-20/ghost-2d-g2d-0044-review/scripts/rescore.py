"""Recompute the published G2D-0044 timing table from the raw corrected records. rescore.py EVIDENCE_DIR"""
import sys, json, zlib, csv, statistics as st, collections
ev = sys.argv[1]
def members(path):
    raw = open(path, 'rb').read(); out = b''
    while raw:
        d = zlib.decompressobj(31); out += d.decompress(raw); raw = d.unused_data
    return [json.loads(l) for l in out.decode().splitlines() if l.strip()]
rows = [r for i in range(4) for r in members(f'{ev}/fixed{i}.gz')]
by = collections.defaultdict(lambda: collections.defaultdict(dict))
for r in rows: by[r['key']][int(r['rep'])][r['arm']] = r
pub = {r['case']: r for r in csv.DictReader(open(f'{ev}/timing.csv'))}
print('records', len(rows), 'all match prior digests', all(str(r['matches']) == 'True' for r in rows), 'gates', all(str(r['gates']) == 'True' for r in rows), 'libraries', sorted({(r['arm'], r['sha'][:12]) for r in rows}))
small = []; worst = 0; tot = collections.Counter()
for key, reps in by.items():
    P = [reps[k] for k in sorted(reps)]; f = lambda g: st.median(100*(float(p['trial'][g])/float(p['base'][g])-1) for p in P)
    e = [100*(float(p['trial']['elapsed'])/float(p['base']['elapsed'])-1) for p in P]; n = int(P[0]['base']['n']); pc = f('elapsed'), f('cold'), f('assembly'), f('rss')
    same = len({p[a]['fields'] for p in P for a in p}) == 1
    q = pub.get(key); d = max(abs(pc[0]-float(q['elapsed_pct'])), abs(pc[1]-float(q['cold_pct'])), abs(pc[2]-float(q['assembly_pct'])), abs(pc[3]-float(q['rss_pct']))) if q else float('nan'); worst = max(worst, d if q else 0)
    print(f'{key:9s} n={n:6d} {P[0]["base"]["backend"]:11s} solver {pc[0]:+6.2f} [{min(e):+6.2f},{max(e):+6.2f}] cold {pc[1]:+6.2f} assembly {pc[2]:+6.2f} rss {pc[3]:+5.2f} wins {sum(x < 0 for x in e)}/{len(e)} one field digest {same} | max difference from published {d:.1e}')
    grp = 'large' if n > 8000 else 'p2' if key == 'p2' else 'small'
    if grp == 'small': small.append(pc[0])
    for p in P: tot[grp, 'base'] += float(p['base']['elapsed']); tot[grp, 'trial'] += float(p['trial']['elapsed'])
print('small family median %.2f%% ; leave-one-out %.2f..%.2f ; summed small %.2f -> %.2f ; summed large %.2f -> %.2f ; worst difference from published %.1e' % (
    st.median(small), min(st.median(small[:i]+small[i+1:]) for i in range(len(small))), max(st.median(small[:i]+small[i+1:]) for i in range(len(small))), tot['small', 'base'], tot['small', 'trial'], tot['large', 'base'], tot['large', 'trial'], worst))
