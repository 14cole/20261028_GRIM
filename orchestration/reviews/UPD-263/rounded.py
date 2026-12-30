"""rounded.py SCRIPT DIGITS CHECKOUT SEED COUNT ...

One of UPD-261's scripts with random stacks (stacked_prisms.py, slanted_joints.py …), its meshes rounded as a file rounds them, in inches:
DIGITS f4 (single precision) or 5, 6, 7 (significant digits).
"""
import sys, pathlib, numpy as np
name, digits = sys.argv[1:3]; sys.argv = ['x', *sys.argv[3:]]; here = pathlib.Path(__file__).resolve().parent.parent / 'UPD-261'
src = (here/name).read_text(encoding='utf-8').replace('pathlib.Path(__file__).with_name(', '(here/')
def rounded(t):
    q = np.asarray(t, float) / .0254
    if digits == 'f4': return q.astype(np.float32).astype(float) * .0254
    n = int(digits); e = np.floor(np.log10(np.maximum(np.abs(q), 1e-30))); f = 10. ** (n - 1 - e); return np.round(q * f) / f * .0254
def Rounded(t, skin=None): return MeshShape(rounded(t), skin=skin)
stacked = (here/'stacked_prisms.py').read_text(encoding='utf-8').replace('MeshBody(MeshShape(', 'MeshBody(Rounded(')
if name == 'stacked_prisms.py': src = stacked
else:
    src = src.replace('MeshBody(MeshShape(', 'MeshBody(Rounded('); old = "(here/'stacked_prisms.py').read_text().split('\\nrows = []')[0]"; assert src.count(old) == 1, src[:2500]; src = src.replace(old, "stacked.split('\\nrows = []')[0]")
print(digits, end=' | '); exec(src)
