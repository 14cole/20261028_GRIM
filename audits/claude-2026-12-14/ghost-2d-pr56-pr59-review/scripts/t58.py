"""PR 58 probes. usage: t58.py ROOT OUT.json"""
import sys, json, warnings, inspect
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.geometry.validation import GeometryAudit
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod.geometry import validate_geometry_snapshot_for_solver
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
KEY = 'TYPE 3 uses air'
def loop(pts, cw):
    p = pts if cw else pts[::-1]
    return ['%g %g %g %g' % (*a, *b) for a, b in zip(p, p[1:] + p[:1])]
OUT = [(-.05, -.05), (-.05, .05), (.05, .05), (.05, -.05)]   # clockwise as listed
INN = [(-.025, -.02), (-.02, .025), (.025, .02), (.02, -.025)]
MATS = ['Dielectrics:', '1 2.2 -0.01 1 0', '2 9 -0.1 1 0', '3 25 -0.1 1 0', '']
def geo(segs):
    lines = ['Title: probe']
    for name, props, edges in segs: lines += ['Segment: ' + name, 'properties: ' + props, *edges, '']
    return '\n'.join(lines + ['IBCS_Resistances:', ''] + MATS)
cases = {
 'plain':        [('o 3', '3 0 0 1 0', loop(OUT, True))],
 'neg2':         [('o 3', '3 0 0 1 2', loop(OUT, True))],
 'neg3':         [('o 3', '3 0 0 1 3', loop(OUT, True))],
 'neg_same':     [('o 3', '3 0 0 1 1', loop(OUT, True))],
 'neg_undef':    [('o 3', '3 0 0 1 7', loop(OUT, True))],
 'neg_minus':    [('o 3', '3 0 0 1 -1', loop(OUT, True))],
 'void_ccw0':    [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 3', '3 0 0 1 0', loop(INN, False))],
 'void_ccw2':    [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 3', '3 0 0 1 2', loop(INN, False))],
 'void_ccw3':    [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 3', '3 0 0 1 3', loop(INN, False))],
 'core5_m2':     [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 5', '5 0 0 1 2', loop(INN, True))],
 'core5_m3':     [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 5', '5 0 0 1 3', loop(INN, True))],
 'inner3_cw2':   [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 3', '3 0 0 2 1', loop(INN, True))],
 'inner3_cw_p1': [('o 3', '3 0 0 1 0', loop(OUT, True)), ('i 3', '3 0 0 1 2', loop(INN, True))],
 'split4':       [('e%d 3' % i, '3 0 0 1 2', [e]) for i, e in enumerate(loop(OUT, True))],
 'split4_plain': [('e%d 3' % i, '3 0 0 1 0', [e]) for i, e in enumerate(loop(OUT, True))],
 'split_mixed':  [('e%d 3' % i, '3 0 0 1 %d' % (2 if i % 2 else 0), [e]) for i, e in enumerate(loop(OUT, True))],
 'two_bodies':   [('a 3', '3 0 0 1 2', loop(OUT, True)), ('b 3', '3 0 0 2 3', loop([(x+.2, y) for x, y in OUT], True))],
 'type2_neg':    [('o 2', '2 0 0 0 2', loop(OUT, True))],
 'type4_neg':    [('o 4', '4 0 0 1 2', loop(OUT, True))],
}
# six split edges (two edges halved)
e = loop(OUT, True); mid = lambda s: (lambda v: ['%g %g %g %g' % (v[0], v[1], (v[0]+v[2])/2, (v[1]+v[3])/2), '%g %g %g %g' % ((v[0]+v[2])/2, (v[1]+v[3])/2, v[2], v[3])])([float(t) for t in s.split()])
six = mid(e[0]) + mid(e[1]) + e[2:]
cases['split6'] = [('s%d 3' % i, '3 0 0 1 2', [x]) for i, x in enumerate(six)]
res = {}
def fields(r): return [[s['rcs_amp_real'], s['rcs_amp_imag']] for s in r['samples']]
for name, segs in cases.items():
    item = {}
    try: data = parse_geometry(geo(segs))
    except Exception as exc: res[name] = dict(parse_error=repr(exc)[:200]); continue
    for mode in ('2d', 'bor'):
        try:
            sig = inspect.signature(validate_geometry_snapshot_for_solver)
            rep = validate_geometry_snapshot_for_solver(build_geometry_snapshot(*data), '.', **({'mode': mode} if 'mode' in sig.parameters else {}))
            item['validate_' + mode] = [w for w in rep.get('warnings', [])]
        except Exception as exc: item['validate_' + mode] = 'ERR ' + repr(exc)[:240]
        try:
            f, _ = GeometryAudit(*data[1:], '.', mode=mode).run(); item['audit_' + mode] = [list(x) for x in f]
        except Exception as exc: item['audit_' + mode] = 'ERR ' + repr(exc)[:240]
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            r = solve_monostatic_rcs_2d(build_geometry_snapshot(*data), [1., 1.1, 1.2], [12., 27., 200.], geometry_units='meters')
        m = r['metadata']; text = solver_report_text(m)
        item.update(fields=fields(r), meta_warnings=[s for s in m.get('warnings', [])], meta_type3=sum(KEY in str(s) for s in m.get('warnings', [])),
                    report_type3=text.count(KEY), python_warnings=[str(x.message)[:200] for x in w if KEY in str(x.message)], gate=m['quality_gate']['passed'],
                    report_lines=[l for l in text.splitlines() if KEY in l])
    except Exception as exc: item['solve'] = 'ERR ' + repr(exc)[:300]
    res[name] = item
json.dump(res, open(out, 'w'), indent=1)
for k, v in res.items():
    print(k, '| 2d-warn', sum(KEY in s for s in v.get('validate_2d', [])) if isinstance(v.get('validate_2d'), list) else v.get('validate_2d'), '| audit2d', [x[2][:70] for x in v.get('audit_2d', []) if isinstance(x, list)] if isinstance(v.get('audit_2d'), list) else v.get('audit_2d'),
          '| meta', v.get('meta_type3'), '| report', v.get('report_type3'), '|', v.get('solve', 'solved'))
