"""Tabulate functional probes (L_ lifecycle, M_ PR54 modes, D_ large audits, pc_ pair checks).  usage: ptab8.py OUTDIR"""
import json, glob, os, sys
import numpy as np
out = sys.argv[1]
def fd(a, b):
    try: A = np.load(a)['fields']; B = np.load(b)['fields']; return '%.1e' % float(np.max(abs(A-B))/np.max(abs(B)))
    except Exception as e: return 'n/a'
def mx(v):
    if isinstance(v, list): v = [mx(x) for x in v if x is not None]; return max(v) if v else None
    return v
for p in sorted(glob.glob(out + '/[LMD]_*.json') + glob.glob(out + '/pc_*.json')):
    d = json.load(open(p)); b = os.path.basename(p)[:-5]; fe = d.get('field_error') or {}
    ref = out + '/L_ref_sep.npz'
    line = '%-26s n=%-6s backend=%-12s pair=%-22s' % (b, d.get('dofs'), d.get('backend'), d.get('sheet_pair'))
    if d.get('max_codex_equilibrated') is not None: line += ' equil=%.1e phys=%.1e field=%.1e' % (d['max_codex_equilibrated'], d['max_codex_physical'], max(fe.values()))
    if d.get('sheet_corrected_columns') and sum(d['sheet_corrected_columns']): line += ' corrected=%d before=%.1e' % (sum(d['sheet_corrected_columns']), mx(d.get('sheet_before')))
    if b.startswith('L_') and os.path.exists(p[:-5] + '.npz') and 'bi' not in b and 'sweep' not in b: line += ' vs_sep=' + fd(p[:-5] + '.npz', ref)
    if d.get('peak_mib'): line += ' peak=%.0f' % d['peak_mib']
    if d.get('spooled_bytes'): line += ' spooled=%.0fMiB' % (d['spooled_bytes']/2**20)
    if d.get('spoolfault'): line += ' fault=' + json.dumps(d['spoolfault'])
    if d.get('paircheck'): line += ' paircheck=' + json.dumps({k: (float('%.2g' % v) if isinstance(v, float) else v) for k, v in d['paircheck'].items()})
    if d.get('warnings'): line += ' WARN=' + ' | '.join(w[:110] for w in d['warnings'][:2])
    if d.get('error'): line += ' ERROR=' + d['error'][:230]
    print(line)
for tag in ('thr4', 'b16', 'bi', 'sweep', 'auto'):
    print(tag, 'memory-vs-separate', fd(out + '/L_%s_memory.npz' % tag, out + '/L_%s_separate.npz' % tag), 'disk-vs-memory', fd(out + '/L_%s_disk.npz' % tag, out + '/L_%s_memory.npz' % tag))
for d_ in (2, 3):
    print('P%d' % d_, 'memory-vs-separate', fd(out + '/M_sheet40_p55memory_p%d.npz' % d_, out + '/M_sheet40_p55separate_p%d.npz' % d_), 'disk-vs-memory', fd(out + '/M_sheet40_p55disk_p%d.npz' % d_, out + '/M_sheet40_p55memory_p%d.npz' % d_))
