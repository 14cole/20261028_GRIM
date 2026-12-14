"""Timing table: old head vs new head, alternating order. usage: ttab12.py TIMEDIR"""
import sys, json, glob, os, re, collections, numpy as np
d = sys.argv[1]; g = collections.defaultdict(lambda: collections.defaultdict(list))
for f in sorted(glob.glob(d + '/*.json')):
    m = re.match(r'(sc\d+)_t(\d)_([a-z]+)_(\d)(_[a-z]+)?\.json', os.path.basename(f))
    if not m: continue
    j = json.load(open(f)); key = (m[1], int(m[2]), m[5] or '')
    npz = f[:-5] + '.npz'; g[key][m[3]].append(dict(rep=int(m[4]), seconds=j.get('seconds'), peak=j.get('peak_mib'), cpu=j.get('cpu_seconds'), dofs=j.get('dofs'), error=j.get('error'),
        fields=np.load(npz)['fields'] if os.path.exists(npz) else None, meta={k: j.get(k) for k in ('coefficients_total', 'operator_bytes', 'inverse_bytes', 'far_max_rank', 'inverse_max_rank', 'factorizations', 'lists', 'near_bytes', 'far_bytes', 'spooled_bytes')},
        stages=j.get('stages'), crc=j.get('crcprobe')))
out = []
for key in sorted(g):
    cfgs = g[key]; allr = [r for c in cfgs.values() for r in c if r['fields'] is not None]
    bit = all(np.array_equal(allr[0]['fields'], r['fields']) for r in allr) if allr else None
    def strip(m): return {k: v for k, v in m.items() if k != 'operator_bytes'}
    same = all(strip(r['meta']) == strip(allr[0]['meta']) for r in allr) if allr else None
    print(f"{key[0]} threads={key[1]} {key[2] or 'separate'}  unknowns={allr[0]['dofs'] if allr else None}  fields bit-identical across all runs: {bit}  same counts/ranks/storage: {same}")
    for c in ('main', 'oldoff', 'oldon', 'newoff', 'newon'):
        if c not in cfgs: continue
        rs = sorted(cfgs[c], key=lambda r: r['rep'])
        print(f"    {c:7s} wall s {[round(r['seconds'], 2) if r['seconds'] else r['error'] for r in rs]}  cpu s {[round(r['cpu'], 1) for r in rs]}  peak MiB {[round(r['peak'], 1) for r in rs]}  operator bytes {rs[0]['meta']['operator_bytes']}")
        out.append(dict(scene=key[0], threads=key[1], pairing=key[2] or 'separate', cfg=c, seconds=[r['seconds'] for r in rs], cpu=[r['cpu'] for r in rs], peak_mib=[r['peak'] for r in rs], unknowns=rs[0]['dofs'], bit_identical=bit, same_counts=same))
        for r in rs:
            if r['crc']:
                sc = r['crc']['scans']; print('      CRC scans:', len(sc), 'total s %.3f' % sum(s['seconds'] for s in sc), 'bytes/scan max %.0f MiB' % (max(s['bytes'] for s in sc)/2**20), 'worker checksum s %.3f (%d calls)' % (r['crc']['worker_seconds'], r['crc']['worker_calls']),
                                 'non-contiguous arrays', max(s['noncontiguous'] for s in sc), 'spooled arrays read', sum(s['spooled'] for s in sc), 'largest spooled MiB %.1f' % (max(s['spooled_max_bytes'] for s in sc)/2**20))
                for s in sc: print('         %-42s %.3f s  %.0f MiB  %d blocks  rate %.2f GiB/s  spooled %d' % (s['stage'], s['seconds'], s['bytes']/2**20, s['blocks'], s['bytes']/2**30/max(s['seconds'], 1e-9), s['spooled']))
json.dump(out, open(os.path.join(d, '..', 'time12_table.json'), 'w'))
