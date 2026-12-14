import json, glob, sys, os, numpy as np
O = sys.argv[1]
def F(n):
    p = '%s/r59_%s.npz' % (O, n)
    return np.load(p) if os.path.exists(p) else None
dense = F('dense'); 
def err(z, ref):
    if z is None or ref is None or z['fields'].shape != ref['fields'].shape: return None
    return {p: float(abs(z['fields'][z['pol'] == p] - ref['fields'][ref['pol'] == p]).max()/abs(ref['fields'][ref['pol'] == p]).max()) for p in ('VV', 'HH')}
for f in sorted(glob.glob(O + '/r59_*.json')):
    n = os.path.basename(f)[4:-5]; d = json.load(open(f)); s = d.get('selection') or {}; fl = d.get('fault') or {}
    e = err(F(n), dense); 
    print('%-16s' % n, 'ERR ' + d['error'][:150] if d.get('error') else 'ok', '| dofs', d.get('dofs'), d.get('backend'), d.get('operators'), '| %.1fs %.0f MiB' % (d.get('seconds') or 0, d.get('peak_mib') or 0))
    if s.get('failed_attempts') or s.get('sheet_tile_retry'): print('     failed:', [(a['backend'], a['error'], round(a['wall_seconds'], 1)) for a in s.get('failed_attempts') or []], 'retry threads', (s.get('sheet_tile_retry') or {}).get('assembly_threads'), '| retry_order', s.get('retry_order'))
    if fl: print('     fault calls', fl['calls'], 'fired', fl['fired'], fl['log'][:8])
    if e: print('     vs dense', {k: '%.2e' % v for k, v in e.items()}, '| sheet_before', d.get('sheet_before'), 'checked', d.get('sheet_checked'), 'corrected', d.get('sheet_corrected_columns'), 'max_be', d.get('max_backward_error'))
    for w in (d.get('warnings') or [])[:4]: print('     W:', w[:170])
    if d.get('left_in_tmpdir') is not None: print('     tmpdir:', d['left_in_tmpdir'])
