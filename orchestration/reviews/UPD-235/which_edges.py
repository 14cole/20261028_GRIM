"""which_edges.py CHECKOUT SEED NUMBER [GHZ] [coated]: for one rocket of rings_and_coatings.py, the edges that count (length times share, by place and faces) in the one solid and in the assembly."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree, seed, number = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ghz = float(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != 'coated' else 1.5
src = pathlib.Path(__file__).with_name('rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; keep = sys.argv; sys.argv = ['x', tree, str(seed), '0']+(['coated'] if 'coated' in keep else []); exec(src); sys.argv = keep
one, many, text = design(np.random.default_rng([seed, number])); print(text); got = []
if 'lines' in sys.argv:
    for l, c in design.solids: print('   solid', c, ' '.join(f'({x*1e3:.2f},{y*1e3:.2f})' for x, y in (l if len(l) < 14 else l[11:])))
    print('   one solid', ' '.join(f'({x*1e3:.2f},{y*1e3:.2f})' for x, y in design.one[11:]))
for t, c in (one, many):
    b = MeshBody(MeshShape(t, skin=c) if coated else MeshShape(t), bounces=1); e = b.edges_at(np.array([ghz])); s = (e.share @ e.rungs)[:, 0]; out = {}
    for i in np.flatnonzero(s > 1e-3):
        rad = np.hypot(*e.middle[i, :2]); w = np.r_[e.middle[i, :2]/max(rad, 1e-12), 0.]; f = sorted((round(float(x@w), 1)+0., round(float(x[2]), 1)+0.) for x in e.faces[i]); k = (round(float(e.middle[i, 2])*1e3, 0), round(rad*1e3/2)*2, str(f), str(sorted(e.skins[i].tolist())) if coated else ''); out[k] = out.get(k, 0)+s[i]*e.length[i]
    got.append(out); size = b.shape.extent
print(f'extent {size:.2f} m. height mm, radius mm (even), faces as (outward, up): one solid / assembly, m of edge')
for k in sorted(set(got[0]) | set(got[1]), key=lambda k: (-k[0], k[1])):
    x, y = got[0].get(k, 0.), got[1].get(k, 0.)
    if abs(x-y) > .03*max(x, y): print(f'   {k[0]:7.0f} {k[1]:5.0f} {k[2]} {k[3]}: {x:.3f} / {y:.3f}')
