"""Tabulate PR 54 / PR 55 battery results.  usage: tab8.py OUTDIR [a54|a55|c54|u]"""
import json, os, sys, glob
import numpy as np
out = sys.argv[1]; which = sys.argv[2:] or ['a54', 'a55', 'c54', 'u']
def L(p):
    try: return json.load(open(p))
    except Exception: return None
def f(v): return '   -    ' if v is None else '%8.2e' % v
def mx(v):
    if v is None: return None
    if isinstance(v, (list, tuple)):
        v = [mx(x) for x in v]; v = [x for x in v if x is not None]
        return max(v) if v else None
    return v
def fe(d): return mx(list((d.get('field_error') or {}).values()))
def fdiff(a, b):
    try: A = np.load(a); B = np.load(b)
    except Exception: return None
    w = 0.
    for k in A.files:
        if k in B.files and A[k].shape == B[k].shape and A[k].dtype.kind in 'cf':
            w = max(w, float(np.max(np.abs(A[k] - B[k])) / max(np.max(np.abs(A[k])), 1e-300)))
    return w
if 'a54' in which:
    print('PR54 mixed sheet: main vs p54 (144 columns unless noted; all-row dense reference)')
    print('%-14s %6s %9s | %8s %8s %8s | %8s %8s %8s | %8s %8s %4s | %6s %6s %s' % ('geo','n','cond','m.equil','m.phys','m.field','p.equil','p.phys','p.field','before','checked','corr','t.main','t.p54','err'))
    for p in sorted(glob.glob(out + '/a54_*_main.json')):
        g = os.path.basename(p)[4:-10]; a = L(p); b = L(out + '/a54_%s_p54.json' % g)
        if not a or not b: print(g, 'missing'); continue
        e = (a.get('error') or '')[:40] + '|' + (b.get('error') or '')[:60]
        print('%-14s %6s %9.2e | %s %s %s | %s %s %s | %s %s %4s | %6.1f %6.1f %s' % (g, a.get('dofs'), a.get('dense_condition') or 0, f(a.get('max_codex_equilibrated')), f(a.get('max_codex_physical')), f(fe(a)),
              f(b.get('max_codex_equilibrated')), f(b.get('max_codex_physical')), f(fe(b)), f(mx(b.get('sheet_before'))), f(mx(b.get('sheet_checked'))), sum(b.get('sheet_corrected_columns') or [0]),
              (a.get('stages') or {}).get('compressed_assembly', 0) + (a.get('stages') or {}).get('factorization', 0) + (a.get('stages') or {}).get('linear_solve', 0),
              (b.get('stages') or {}).get('compressed_assembly', 0) + (b.get('stages') or {}).get('factorization', 0) + (b.get('stages') or {}).get('linear_solve', 0), e if e != '|' else ''))
        for r in b.get('sheet_record') or []:
            if r.get('acceptable_columns_made_worse'): print('      side effect:', r)
if 'a55' in which:
    print('\nPR55: separate / memory / disk (p55), all-row dense reference')
    print('%-14s %6s | %8s %8s %8s | %8s %8s %8s | %8s %8s %8s | %8s %8s %8s | %9s %9s %9s | %s' % ('geo','n','s.equil','m.equil','d.equil','s.field','m.field','d.field','m-s','d-m','s-p54','t.sep','t.mem','t.disk','coef.sep','coef.mem','coef.dsk','err'))
    for p in sorted(glob.glob(out + '/a55_*_separate.json')):
        g = os.path.basename(p)[4:-14]; s = L(p); m = L(out + '/a55_%s_memory.json' % g); d = L(out + '/a55_%s_disk.json' % g)
        if not s or not m or not d: print(g, 'missing'); continue
        t = lambda x: (x.get('stages') or {}).get('compressed_assembly', 0)
        e = '|'.join((x.get('error') or '')[:40] for x in (s, m, d))
        print('%-14s %6s | %s %s %s | %s %s %s | %s %s %s | %8.2f %8.2f %8.2f | %9s %9s %9s | %s %s' % (g, s.get('dofs'), f(s.get('max_codex_equilibrated')), f(m.get('max_codex_equilibrated')), f(d.get('max_codex_equilibrated')),
              f(fe(s)), f(fe(m)), f(fe(d)), f(fdiff(out + '/a55_%s_memory.npz' % g, out + '/a55_%s_separate.npz' % g)), f(fdiff(out + '/a55_%s_disk.npz' % g, out + '/a55_%s_memory.npz' % g)), '',
              t(s), t(m), t(d), s.get('coefficients_total'), m.get('coefficients_total'), d.get('coefficients_total'), m.get('sheet_pair'), e if e != '||' else ''))
if 'c54' in which:
    print('\nPR54 contact fit: dielectric-only bodies, main vs p54 per mode')
    print('%-12s %-9s %6s | %8s %8s %8s %5s %7s %7s | %8s %8s %8s %5s %7s %7s | %8s %s' % ('geo','mode','n','m.equil','m.phys','m.field','rank','t','opMiB','p.equil','p.phys','p.field','rank','t','opMiB','p-m','tol'))
    for p in sorted(glob.glob(out + '/c54_*_main_*.json')):
        b = os.path.basename(p)[4:-5]; g, e = b.rsplit('_main_', 1); a = L(p); q = L(out + '/c54_%s_p54_%s.json' % (g, e))
        if not a or not q: print(g, e, 'missing'); continue
        t = lambda x: sum((x.get('stages') or {}).get(k, 0) for k in ('compressed_assembly', 'factorization', 'linear_solve'))
        print('%-12s %-9s %6s | %s %s %s %5s %7.2f %7.1f | %s %s %s %5s %7.2f %7.1f | %s %s %s' % (g, e, a.get('dofs'), f(a.get('max_codex_equilibrated')), f(a.get('max_codex_physical')), f(fe(a)), a.get('inverse_max_rank'), t(a), (a.get('operator_bytes') or 0)/2**20,
              f(q.get('max_codex_equilibrated')), f(q.get('max_codex_physical')), f(fe(q)), q.get('inverse_max_rank'), t(q), (q.get('operator_bytes') or 0)/2**20, f(fdiff(out + '/c54_%s_main_%s.npz' % (g, e), out + '/c54_%s_p54_%s.npz' % (g, e))), q.get('tolerances'), (a.get('error') or '')[:30] + (q.get('error') or '')[:30]))
if 'u' in which:
    print('\nUnaffected formulations: main vs p54 vs p55 field differences')
    for p in sorted(glob.glob(out + '/u_*_main.json')):
        g = os.path.basename(p)[2:-10]; a = L(p)
        print('%-18s n=%6s backend=%s equil=%s field=%s  p54-main=%s p55-main=%s' % (g, a.get('dofs'), a.get('backend'), f(a.get('max_codex_equilibrated')), f(fe(a)), f(fdiff(out + '/u_%s_p54.npz' % g, out + '/u_%s_main.npz' % g)), f(fdiff(out + '/u_%s_p55.npz' % g, out + '/u_%s_main.npz' % g))))
