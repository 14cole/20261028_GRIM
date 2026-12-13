"""Tabulate audit JSONs: tab.py OUTDIR PREFIX  (PREFIX audit_ or rob_ ...)"""
import glob, json, os, sys
d, pre = sys.argv[1:3]; order = {'main': 0, 'standard': 1, 'contact': 2, 'weighted': 3, 'both': 4}
rows = []
for f in sorted(glob.glob(os.path.join(d, pre + '*.json'))):
    name = os.path.basename(f)[len(pre):-5]; case, cfg = name.rsplit('_', 1); r = json.load(open(f)); rows.append((case, order.get(cfg, 9), cfg, r))
print('| case | config | N | backend | phys BE | equil BE | compw BE | op row err | op worst rel row | field err | inv rank | far rank | op MB | inv MB | coef frac | contact mid/strip | s |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
g = lambda v, f='%.2e': '-' if v is None else f % v
for case, _, cfg, r in sorted(rows, key=lambda t: (t[0], t[1])):
    if r.get('error'): print('| %s | %s | ERROR %s |' % (case, cfg, r['error'][:150])); continue
    fe = max(r['field_error'].values()) if r.get('field_error') else None; ev = r.get('contact_events') or {}
    cf = r.get('coefficient_fraction'); cf = max((c for c in cf if c is not None), default=None) if isinstance(cf, list) else cf
    print('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %.0f |' % (case, cfg, r['dofs'], str(r['backend']).replace('cpu_', ''), g(r.get('max_codex_physical')), g(r.get('max_codex_equilibrated')),
          g(r.get('max_componentwise')), g(r.get('operator_global_row_error')), g(r.get('operator_worst_relative_row_error')), g(fe), r.get('inverse_max_rank'), r.get('far_max_rank'),
          g((r.get('operator_bytes') or 0)/1e6, '%.0f'), g((r.get('inverse_bytes') or 0)/1e6, '%.0f'), g(cf, '%.3f'), '%s/%s' % (len(ev.get('middle', [])), len(ev.get('strip', []))), r['seconds']))
