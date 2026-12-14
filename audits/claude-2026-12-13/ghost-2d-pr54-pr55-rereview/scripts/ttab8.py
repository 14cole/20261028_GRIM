"""Timing table.  usage: ttab8.py OUTDIR TAG"""
import json, glob, os, sys, statistics as st
import numpy as np
out, tag = sys.argv[1], sys.argv[2]
rows = {}
for p in sorted(glob.glob('%s/%s_sc*_r*.json' % (out, tag))):
    b = os.path.basename(p)[len(tag)+1:-5]; sc, c, r = b.split('_'); d = json.load(open(p)); rows.setdefault((int(sc[2:]), c), []).append((int(r[1:]), d, p))
def med(v): v = [x for x in v if x is not None]; return st.median(v) if v else float('nan')
def fd(a, b):
    try: A = np.load(a)['fields']; B = np.load(b)['fields']; return float(np.max(abs(A-B))/np.max(abs(B)))
    except Exception: return float('nan')
print('%5s %-5s %2s %6s | %7s %7s %7s %6s %6s %6s %6s | %7s %7s %6s %6s | %9s %6s %6s %4s %4s | %8s %8s %8s | %s' % ('scene','cfg','n','dofs','wall','net','asm','fact','solve','spW','spR','peak','fcst','tmpMiB','cache','coef','opMiB','invMiB','rkF','rkI','sampBE','rowBE','vs sep','err'))
for (sc, c) in sorted(rows, key=lambda k: (k[0], ['main','p54','sep','mem','disk'].index(k[1]))):
    L = rows[(sc, c)]; D = [d for _, d, _ in L]; g = lambda k: med([d.get(k) for d in D]); s = lambda k: med([(d.get('stages') or {}).get(k) for d in D])
    d0 = D[0]; ref = '%s/%s_sc%d_sep_r%d.npz' % (out, tag, sc, L[0][0])
    mxl = lambda v: (max(v) if isinstance(v, list) else v) if v is not None else float('nan')
    errs = ';'.join(sorted(set((d.get('error') or '')[:50] for d in D if d.get('error'))))
    print('%5d %-5s %2d %6s | %7.2f %7.2f %7.2f %6.2f %6.2f %6.2f %6.2f | %7.0f %7.0f %6.0f %6.0f | %9.0f %6.0f %6.0f %4s %4s | %8.1e %8.1e %8.1e | %s' % (sc, c, len(D), d0.get('dofs'), g('seconds'), med([d.get('seconds_net', d.get('seconds')) for d in D]),
          s('compressed_assembly'), s('factorization'), s('linear_solve'), s('compressed_spool_write') if s('compressed_spool_write') == s('compressed_spool_write') else 0, s('compressed_spool_read') if s('compressed_spool_read') == s('compressed_spool_read') else 0,
          g('peak_mib'), g('forecast_peak_mib'), (d0.get('spooled_bytes') or 0)/2**20, max([d.get('page_cache_growth_mib') or 0 for d in D]), g('coefficients_total'), (d0.get('operator_bytes') or 0)/2**20, (d0.get('inverse_bytes') or 0)/2**20,
          d0.get('far_max_rank'), d0.get('inverse_max_rank'), max([mxl(d.get('sampled_backward_error')) for d in D]), max([d.get('exact_row_backward_error') or float('nan') for d in D]), max([fd(p[:-5]+'.npz', '%s/%s_sc%d_sep_r%d.npz' % (out, tag, sc, r)) for r, _, p in L]), errs))
