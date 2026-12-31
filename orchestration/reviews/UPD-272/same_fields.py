"""same_fields.py CHECKOUT OUT.pkl SCRIPT [ARGS ...]: run one of the scripts of these reviews on a checkout and keep every result of the PO Solver's MeshBody.fields in it (SCRIPT relative to orchestration/reviews).
same_fields.py compare OLD.pkl NEW.pkl [show]: which looks have changed between two versions. A look counts as `level` if it lies in the plane of a face beside a sharp edge or a small rounding
of its mesh, within 2e-4 rad: only there UPD-272 may change anything on a body whose rays start alike. Told apart: bodies whose number of start points for rays has changed."""
import hashlib, os, pickle, runpy, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))

if sys.argv[1] == 'compare':
    old, new = (pickle.load(open(f, 'rb')) for f in sys.argv[2:4]); n = min(len(old), len(new)); assert all(a['key'] == b['key'] for a, b in zip(old[:n], new[:n])), 'the two runs saw other bodies'
    count = dict(calls=0, looks=0, same=0, level=0, level_changed=0, other_changed=0, moved=0, moved_looks=0, moved_changed=0); worst = [0., 0., 0.]
    for i, (a, b) in enumerate(zip(old[:n], new[:n])):
        f, g = a['F'], b['F']; differ = (f != g).reshape(len(f), -1).any(axis=1); count['calls'] += 1
        l = lambda x: 20 * np.log10(np.maximum(np.abs(x[..., :2]), 1e-12)); d = np.abs(l(f) - l(g)); near = np.maximum(l(f), l(g)) > l(f).max(axis=0) - 40; most = (d * near).reshape(len(f), -1).max(axis=1)
        if a['starts'] != b['starts']: count['moved'] += 1; count['moved_looks'] += len(f); count['moved_changed'] += int(differ.sum()); worst[2] = max(worst[2], most.max()); continue
        level = a['level']; count['looks'] += len(f); count['same'] += int((~differ).sum()); count['level'] += int(level.sum()); count['level_changed'] += int((differ & level).sum()); other = differ & ~level
        far = other & (most > 1e-6); count['other_changed'] += int(far.sum()); worst[0] = max(worst[0], (most * level).max()); worst[1] = max(worst[1], (most * ~level).max())
        if far.any() and 'show' in sys.argv: print(f'   call {i}: {int(far.sum())} of {len(f)} looks that are not level have changed, up to {most[far].max():.2g} dB; first {a["looks"][np.flatnonzero(far)[0]]}')
    print(f'{count["calls"]} runs (of {len(old)} and {len(new)}); the rays start alike in {count["calls"] - count["moved"]} of them: {count["looks"]} looks, the same to the last bit {count["same"]}; level looks {count["level"]}, changed {count["level_changed"]}, up to {worst[0]:.2f} dB'
          f'; other looks changed by more than 1e-6 dB {count["other_changed"]}, all others at most {worst[1]:.1g} dB')
    print(f'   more or fewer rays start in {count["moved"]} runs: {count["moved_changed"]} of {count["moved_looks"]} looks differ, up to {worst[2]:.2f} dB (levels within 40 dB of the peak)'); sys.exit()

tree, out, script = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as m
assert os.path.abspath(m.__file__).startswith(tree), m.__file__
kept, plain = [], m.MeshBody.fields


def fields(self, directions, ghz, *args, **more):
    F = plain(self, directions, ghz, *args, **more); looks = np.atleast_2d(np.asarray(directions, float)); level = np.zeros(len(looks), bool)
    edges = self.edges_at(np.atleast_1d(np.asarray(ghz, float))) if hasattr(self, 'edges_at') else None
    if edges is not None and len(edges.faces):
        normals = np.unique(np.round(np.asarray(edges.faces, float).reshape(-1, 3), 7), axis=0)
        for part in np.array_split(np.arange(len(normals)), max(1, len(normals) * len(looks) // 4_000_000)): level |= (np.abs(looks @ normals[part].T) < 2e-4).any(axis=1)
    key = hashlib.sha1(); [key.update(np.ascontiguousarray(np.asarray(v, float)).tobytes()) for v in (self.shape.triangles, looks, np.atleast_1d(ghz))]
    kept.append(dict(key=key.hexdigest(), F=np.array(F), looks=looks, level=level, starts=len(self._bounces.corners) if getattr(self, '_bounces', None) is not None else 0)); return F


m.MeshBody.fields = fields; path = os.path.join(here, '..', script); sys.argv = [path, tree, *sys.argv[4:]]
try: runpy.run_path(path, run_name='__main__')
except SystemExit: pass
finally: pickle.dump(kept, open(out, 'wb')); print(f'{len(kept)} runs of the PO Solver kept', flush=True)
