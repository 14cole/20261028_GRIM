"""Build a review patch from the given clean, disposable copy. No source files on main are edited."""
import difflib
from pathlib import Path
import sys
src = Path(__file__).resolve().parent
tree = Path(sys.argv[1])
base = tree/'ghost_backend'/'twod'
native = base/'assembly'/'native'
diff = []

def update(path, text):
    original = path.read_bytes()
    ending = b'\r\n' if b'\r\n' in original else b'\n'
    after = text.encode().replace(b'\n', ending)
    label = 'tools/GHOST/' + path.relative_to(tree).as_posix()
    diff.extend(difflib.diff_bytes(difflib.unified_diff, original.splitlines(keepends=True),
                                  after.splitlines(keepends=True), ('a/'+label).encode(), ('b/'+label).encode()))
    tmp = path.with_suffix('.changed')
    with tmp.open('xb') as out:
        out.write(after)
    tmp.replace(path)

def sub(s, old, new):
    if s.count(old) != 1:
        raise ValueError('unexpected context: '+old[:50])
    return s.replace(old, new)

p = native/'near.c'
code = (src/'near.c').read_text()
code = code[code.index('void nodes'):]
for name in ('nodes', 'weight', 'fixed'):
    code = sub(code, 'void '+name+'(', 'EXPORT void ghost_near_p1_'+name+'(')
code = code.replace('count ', 'int64_t ')
intro = """
/* P1 panels. Frame rows contain origin, two edge vectors, normal and
   two orientation flags. Python validates the shapes and owns all storage.
   Kernel evaluation and complex contractions stay on their original paths. */
"""
update(p, p.read_text().rstrip()+'\n'+intro+code)
p = native/'near.py'
update(p, p.read_text().rstrip()+'\n'+(src/'p1.txt').read_text())
p = native/'build.py'
update(p, sub(p.read_text(), "'ghost_near_has_fused'),",
              "'ghost_near_has_fused', 'ghost_near_p1_nodes', 'ghost_near_p1_weight',\n             'ghost_near_p1_fixed'),"))
p = base/'operators.py'
text = sub(p.read_text(), """    diff = obs_pts[:, :, None, :] - src_pts[:, None, :, :]
    dist = np.sqrt(np.sum(diff * diff, axis=3))
    dist_safe = np.maximum(dist, EPS)""", """    from ghost_backend.twod.assembly.native import near
    geometry = near.p1_fixed(obs_pts, src_pts, normals)
    if geometry is None:
        diff = obs_pts[:, :, None, :] - src_pts[:, None, :, :]
        dist = np.sqrt(np.sum(diff * diff, axis=3))
        if compute_double_layer:
            dot = np.sum(diff * normals[:, None, None, :], axis=3)
    else:
        dist, dot = geometry
    dist_safe = np.maximum(dist, EPS)""")
text = sub(text, """        if obs_normal_deriv:
            proj = np.sum(
                diff * normals[:, None, None, :], axis=3
            ) / dist_safe
            dk_vals = -derivative * proj
        else:
            proj = np.sum(
                diff * normals[:, None, None, :], axis=3
            ) / dist_safe
            dk_vals = derivative * proj""", """        proj = dot / dist_safe
        dk_vals = (-derivative if obs_normal_deriv else derivative) * proj""")
old = """    def blocks(pick, x0, y0, weights, acute=False):
"""
text = sub(text, old, old+"""        if not acute:
            from ghost_backend.twod.assembly.native import near
            result = near.p1_touching(
                origin, d_o, d_s, normals, obs_start, src_start, x0, y0, weights,
                compute_single_layer, compute_double_layer, obs_normal_deriv,
                lambda r: _near_kernel_values(k0, r, compute_single_layer, compute_double_layer, table))
            if result is not None:
                scale = (obs_len * src_len)[:, None, None]
                return result[0] * scale, result[1] * scale
""")
update(p, text)
if len(sys.argv)>2:
    Path(sys.argv[2]).write_bytes(b''.join(diff))
