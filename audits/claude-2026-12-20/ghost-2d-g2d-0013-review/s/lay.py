"""Reviewer's layout probe: dump the real spatial ordering, leaves and equation blocks before any assembly, for independent analysis.
usage (cwd = empty folder): lay.py SCRIPTS TREE case [case...]
Adds reviewer cases trio_F_N (shell N, core 5N/8, two tiny cores of 24 and 12 panels, four materials) and knot_F_N (shell N, three cores of 48, 20 and 10 panels)."""
import sys, os, runpy, json, numpy as np
scripts, root, *names = sys.argv[1:]; sys.path.insert(0, scripts)
import cases, trace_fit
kit = cases.shape
def shape(b, case):
    fam, f, n = case.split('_')
    if fam not in ('trio', 'knot'): return kit(b, case)
    f, n = int(f)/1000., int(n); L = ['Title: reviewer ' + case]
    def loop(label, count, mat, rx, ry, x, y, turn, wob):
        t = -2*np.pi*np.arange(count)/count; s = 1 + wob*np.cos(3*t + .3); c_, s_ = np.cos(turn), np.sin(turn)
        X = rx*np.cos(t)*s; Y = ry*np.sin(t)*s; P = np.stack([X*c_ - Y*s_ + x, X*s_ + Y*c_ + y], 1)
        kind = 3 if mat.endswith(' 0') else 5; L.extend(['Segment: %s %d' % (label, kind), 'properties: %d 1 0 %s' % (kind, mat)])
        for p, q in zip(P, np.roll(P, -1, 0)): L.append(' '.join('%.16g' % z for z in [*p, *q]))
    loop('shell', n, '1 0', .1, .085, 0, 0, .12, .04)
    if fam == 'trio':
        loop('a', 5*n//8, '1 2', .030, .022, -.038, .004, .5, .05); loop('b', 24, '1 3', .0022, .0015, .041, -.012, -.3, .1); loop('c', 12, '1 4', .0012, .0009, .020, .046, .7, .08)
    else:
        loop('a', 48, '1 2', .004, .003, -.05, .01, .5, .05); loop('b', 20, '1 3', .0018, .0014, .045, -.02, -.3, .1); loop('c', 10, '1 4', .001, .0008, .0, .05, .7, .08)
    L += ['', 'Dielectrics:', '1 3.4 -0.08 1 0', '2 400 0 1 0', '3 11 -0.4 1.8 -0.04', '4 6 -0.2 1.3 -0.02', '']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(L))), str(b.ROOT), f, 'meters'
cases.shape = shape
class Stop(BaseException): pass
def install(hm, rec):
    def measure(oracle, targets):
        t = targets[0]; tree = t.tree; leaves = np.flatnonzero(tree.left < 0)
        dm = t.oracle.layout['dof_map']
        np.savez(rec['case'] + '.npz', order=t.order, position=t.position, start=tree.start[leaves], stop=tree.stop[leaves], coordinates=t.coordinates, n=t.n,
                 min_rows=hm.SAMPLE_MIN_ROWS, sample_bytes=hm.SAMPLE_BYTES, keys=np.array([json.dumps([str(k[0]), str(k[1])]) for k in dm]), ranges=np.array([list(v) for v in dm.values()]), paired=bool(hm._paired_densities(targets)), ntargets=len(targets))
        raise Stop()
    hm._assemble = measure
trace_fit.install = install; os.environ['TRACES'] = '{}'
for case in names:
    sys.argv = ['run.py', root, case, 'weighted', 'layout', 'variant=x2_1', 'nested_flux=1', 'fitseed=43']
    try: runpy.run_path(os.path.join(scripts, 'run.py'), run_name='__main__')
    except Stop: print(case, 'dumped', flush=True)
