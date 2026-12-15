"""Component-level faults in polynomial projection and retained (polynomial) tile storage.
usage: tproj.py ROOT OUT.json
My own operator (a smooth Hankel-type kernel on an asymmetric open curve, 360 unknowns, tiles of 45), my own sparse
prolongation (linear interpolation onto every second node). Every scenario is a fresh operator. A scenario is
'silent' when the projected operator or the restored operator is returned without an error and differs from the
undamaged result by more than 1e-9 relative.
"""
import json, sys, tempfile, os
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.special import hankel2
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.compressed.projection import project_operator
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.compressed.polarization_cache import SpooledOperator
import ghost_backend.compressed.projection as pj
n = 360; t = np.linspace(0, 1, n)**1.3
xy = np.column_stack((2*t + .3*np.sin(5*t), .6*np.cos(3*t) + .2*t*t))
d = np.linalg.norm(xy[:, None] - xy[None], axis=2); np.fill_diagonal(d, 1.)
A = .25j*hankel2(0, 3.1*d)*(1 + .1*np.outer(np.sin(7*t), np.cos(4*t))); np.fill_diagonal(A, 2.5 + .3j*np.cos(9*t))
class Source:
    calls = entries = dropped_routes = 0
    def __init__(self, m): self.n = len(m); self.matrix = m
    def get_with_error(self, rows, cols):
        self.calls += 1; self.entries += len(rows)*len(cols); return self.matrix[np.ix_(rows, cols)], np.zeros((len(rows), len(cols)))
m = n//2; rows = np.arange(n); P = sparse.lil_matrix((n, m))
for i in range(n):
    c = i//2
    if i % 2 == 0 or c + 1 >= m: P[i, min(c, m-1)] = 1.
    else: P[i, c] = .5; P[i, c+1] = .5
P = P.tocsr(); cxy = xy[::2][:m]
def fine(): return StreamedOperator(Source(A), xy, tile=45)
def lowrank_key(h): return next(k for k, p in h.tiles.items() if p[1] is not None)
def dense_key(h): return next((k for k, p in h.tiles.items() if p[1] is None and k[0] != k[1]), None) or next(k for k, p in h.tiles.items() if p[1] is None)
def full(h): return h.get(np.arange(h.n), np.arange(h.n))
ref_c = full(project_operator(fine(), P, cxy, 2**26, tile=45)); ref_f = full(fine())
rep = dict(root=os.path.basename(os.path.dirname(os.path.dirname(root.rstrip('/')))), n=n, coarse=m, tiles=len(fine().tiles), lowrank_tiles=sum(p[1] is not None for p in fine().tiles.values()),
           projection_error_clean=float(np.linalg.norm(ref_c - P.T @ A @ P)/np.linalg.norm(P.T @ A @ P)), scenarios=[])
def record(name, fn, reference):
    item = dict(name=name)
    try:
        value = fn(); item['error'] = None; item['difference'] = float(np.linalg.norm(value - reference)/np.linalg.norm(reference)); item['outcome'] = 'SILENT' if item['difference'] > 1e-9 else 'harmless'
    except BaseException as exc:
        item['error'] = '{}: {}'.format(type(exc).__name__, str(exc)[:160]); item['outcome'] = 'stopped_integrity' if type(exc).__name__ == 'OperatorIntegrityError' else 'stopped_other'
    rep['scenarios'].append(item); print(name, '|', item['outcome'], '|', item.get('difference'), '|', item['error'])
def bump(h, key, side, how='entry'):
    a = h.tiles[key][side]
    if how == 'entry': a[0, 0] += 1e-2*np.sqrt(np.mean(abs(a)**2))
    elif how == 'bit':
        v = np.array([a[0, 0]]); v.view(np.uint64)[0] ^= np.uint64(1) << np.uint64(40); a[0, 0] = v[0]
    elif how == 'nan': a[0, 0] = np.nan
for side, pick, label in ((0, dense_key, 'dense'), (0, lowrank_key, 'left'), (1, lowrank_key, 'right')):
    for how in ('entry', 'bit'):
        def before(side=side, pick=pick, how=how):
            h = fine(); bump(h, pick(h), side, how); return full(project_operator(h, P, cxy, 2**26, tile=45))
        record(f'fine damaged before projection ({label}, {how})', before, ref_c)
    def during(side=side, pick=pick):
        h = fine(); original = h.project_sparse; state = {'n': 0}
        def wrapped(*a, **k):
            state['n'] += 1
            if state['n'] == 1: bump(h, pick(h), side)
            return original(*a, **k)
        h.project_sparse = wrapped; return full(project_operator(h, P, cxy, 2**26, tile=45))
    record(f'fine damaged during projection ({label})', during, ref_c)
    def transient(side=side, pick=pick):
        # the coefficient is wrong only while the projection reads it, then returns to its value
        h = fine(); key = pick(h); a = h.tiles[key][side]; saved = a[0, 0]; original = h.project_sparse; state = {'n': 0}
        def wrapped(*aa, **k):
            state['n'] += 1
            if state['n'] == 1: a[0, 0] += 1e-2*np.sqrt(np.mean(abs(a)**2))
            r = original(*aa, **k)
            return r
        h.project_sparse = wrapped
        done = pj._assemble_projection
        def assemble(operator, oracle):
            done(operator, oracle); a[0, 0] = saved
        pj._assemble_projection = assemble
        try: return full(project_operator(h, P, cxy, 2**26, tile=45))
        finally: pj._assemble_projection = done
    record(f'fine wrong only while projection reads it ({label})', transient, ref_c)
    def coarse_after(side=side, pick=pick):
        h = fine(); c = project_operator(h, P, cxy, 2**26, tile=45)
        try: key = pick(c)
        except StopIteration: key = next(iter(c.tiles))
        bump(c, key, side if c.tiles[key][1] is not None else 0); c.verify_integrity('before factorization') if hasattr(c, 'verify_integrity') else None; return full(c)
    record(f'coarse damaged after projection ({label})', coarse_after, ref_c)
with tempfile.TemporaryDirectory() as directory:
    def spool_memory():
        h = fine(); bump(h, dense_key(h), 0); return full(RetainedOperatorSpool(h, directory).restore())
    record('retained storage: tile damaged in memory before the write', spool_memory, ref_f)
    def spool_file(mode):
        h = fine(); s = RetainedOperatorSpool(h, directory); s.file.flush()
        with open(s.path, 'r+b') as f:
            if mode == 'flip': f.seek(1000); b = f.read(1); f.seek(1000); f.write(bytes([b[0] ^ 4]))
            else: f.truncate(os.path.getsize(s.path) - 64)
        return full(s.restore())
    record('retained storage: byte flipped in the file', lambda: spool_file('flip'), ref_f)
    record('retained storage: file truncated', lambda: spool_file('cut'), ref_f)
    def spool_after():
        h = fine(); r = RetainedOperatorSpool(h, directory).restore(); bump(r, lowrank_key(r), 1); r.verify_integrity('before factorization') if hasattr(r, 'verify_integrity') else None; return full(r)
    record('retained storage: tile damaged after the reload', spool_after, ref_f)
    def spool_order():
        h = fine(); s = RetainedOperatorSpool(h, directory); s.records[0], s.records[1] = (s.records[0][0], s.records[1][1]), (s.records[1][0], s.records[0][1]); return full(s.restore())
    record('retained storage: two tile records exchanged', spool_order, ref_f)
    def partner(mode):
        class D(SpooledOperator):
            def store_tile(self, block):
                if mode == 'prewrite' and block[:2] == (1, 0): block[3][0][0, 0] += 1e-2
                super().store_tile(block)
        h = D(Source(A), xy, directory=directory, tile=45)
        if mode == 'flip':
            h.file.flush()
            with open(h.path, 'r+b') as f: f.seek(5000); b = f.read(1); f.seek(5000); f.write(bytes([b[0] ^ 16]))
        if mode == 'records':
            ks = list(h.records); h.records[ks[0]], h.records[ks[9]] = h.records[ks[9]], h.records[ks[0]]
        h.load()
        if mode == 'after': bump(h, lowrank_key(h), 0); h.verify_integrity('before factorization') if hasattr(h, 'verify_integrity') else None
        return full(h)
    for mode in ('prewrite', 'flip', 'records', 'after'): record(f'partner spool: {mode}', lambda mode=mode: partner(mode), ref_f)
    rep['left_in_directory'] = sorted(os.listdir(directory))
open(out, 'w').write(json.dumps(rep)); print(rep['projection_error_clean'], rep['tiles'], rep['lowrank_tiles'], rep['left_in_directory'])
