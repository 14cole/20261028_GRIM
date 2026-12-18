"""Aggregate of mm_summary.json: per geometry the ratios top/own and band/own (time), lowest-frequency condition ratio, ranks and storage, accuracy."""
import json, sys, numpy as np
s = json.load(open(sys.argv[1])); rows = []
print('geometry | dense time own, band2/own, top/own | compressed own, band2/own, top/own | cond(top)/cond(own) at lowest f | max rank lowest f own->top | retained MB lowest f own->top | error vs fine at lowest f own->top | worst compressed-vs-dense own, top')
for g, rs in s.items():
    d = {(r['strategy'], r['method']): r for r in rs}
    if ('own', 'dense') not in d or ('top', 'dense') not in d: continue
    o, t, b = d[('own', 'dense')], d[('top', 'dense')], d.get(('band2', 'dense')); oc, tc, bc = d.get(('own', 'compressed')), d.get(('top', 'compressed')), d.get(('band2', 'compressed'))
    mx = lambda v: max([x for x in (v or [0]) if x is not None] or [0]) if isinstance(v, list) else v
    rk = lambda r: mx(r['rank'][0]) if r and r['rank'] and r['rank'][0] else None
    mb = lambda r: sum(x for x in r['retained'][0] if x)/1e6 if r and r['retained'] and r['retained'][0] else None
    f = lambda v, p='%.2f': '-' if v is None else p % v
    print(g, '|', '%.0fs' % o['seconds'], f(b and b['seconds']/o['seconds']), f(t['seconds']/o['seconds']), '|', f(oc and oc['seconds'], '%.0fs'), f(bc and oc and bc['seconds']/oc['seconds']), f(tc and oc and tc['seconds']/oc['seconds']),
          '|', f(t['cond'][0]/o['cond'][0]), '|', rk(oc), '->', rk(tc), '|', f(mb(oc), '%.0f'), '->', f(mb(tc), '%.0f'), '|', f(o['vs_fine'] and o['vs_fine'][0], '%.1e'), '->', f(t['vs_fine'] and t['vs_fine'][0], '%.1e'),
          '|', f(oc and oc['vs_same_mesh_dense'] and max(oc['vs_same_mesh_dense']), '%.1e'), f(tc and tc['vs_same_mesh_dense'] and max(tc['vs_same_mesh_dense']), '%.1e'))
