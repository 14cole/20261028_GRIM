"""Timing table. usage: ttab60.py TIMEDIR"""
import sys, json, glob, os, collections
g = collections.defaultdict(list)
for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
    d = json.load(open(f)); t = os.path.basename(f)[:-5].split('_'); case, thr, cfg = t[0], t[1], t[2]; disk = 'disk' if len(t) > 4 else ''
    if d.get('error'): print('ERROR', f, d['error'][:80]); continue
    s = d.get('stages') or {}
    g[(case + (' disk' if disk else ''), thr, cfg)].append(dict(n=d['dofs'], wall=d['seconds'], cpu=d['cpu_seconds'], peak=d['peak_mib'], asm=s.get('hmatrix_assembly'), fac=s.get('factorization'), val=s.get('hmatrix_validation'), coef=d.get('coefficients_total'),
        opb=d.get('operator_bytes'), invb=d.get('inverse_bytes'), rank=d.get('far_max_rank'), irank=d.get('inverse_max_rank'), forecast=d.get('forecast_peak_mib'), proto=(d.get('proto') or {}).get('seconds'), spooled=d.get('spooled_bytes'), rej=d.get('rejections')))
print('case | threads | config | unknowns | wall s (runs) | CPU s | peak MiB | assembly s | factorization s | coefficients | operator MiB | inverse MiB | far rank | inverse rank | forecast MiB')
base = {}
for k in sorted(g, key=lambda k: (k[0], k[1], ['main', 'off', 'on', 'proto'].index(k[2]))):
    r = g[k]; m = lambda key: sum(x[key] for x in r)/len(r) if all(x[key] is not None for x in r) else float('nan')
    if k[2] == 'main': base[k[:2]] = (m('wall'), m('cpu'), m('peak'), m('asm'))
    b = base.get(k[:2]); rel = '' if not b or k[2] == 'main' else f'  [wall {100*(m("wall")/b[0]-1):+.1f}%  cpu {100*(m("cpu")/b[1]-1):+.1f}%  peak {100*(m("peak")/b[2]-1):+.1f}%  assembly {100*(m("asm")/b[3]-1):+.1f}%]'
    print(f'{k[0]:11s} {k[1]:3s} {k[2]:5s} {r[0]["n"]:6d} {m("wall"):7.1f} ({", ".join("%.1f" % x["wall"] for x in r)}) {m("cpu"):7.1f} {m("peak"):6.0f} ({", ".join("%.0f" % x["peak"] for x in r)}) {m("asm"):6.1f} {m("fac"):6.1f} {r[0]["coef"]:.4g} {r[0]["opb"]/2**20:7.0f} {r[0]["invb"]/2**20:7.0f} {r[0]["rank"]} {r[0]["irank"]} {r[0]["forecast"] or 0:.0f}{rel}' + (f'  proto crc s {r[0]["proto"]:.2f}' if r[0]['proto'] else '') + (f' REJ {r[0]["rej"]}' if r[0]['rej'] else ''))
same = collections.defaultdict(set)
for k, r in g.items():
    for x in r: same[k[:2]].add((x['coef'], x['opb'], x['invb'], x['rank'], x['irank']))
print('identical coefficient counts/storage/ranks across configurations:', {' '.join(k): len(v) == 1 for k, v in same.items()})
