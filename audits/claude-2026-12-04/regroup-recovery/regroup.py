"""Run tol.py with only the cluster-ordering coordinates rotated (Codex's order_only.py rule; ORDER_DEG, default 30).
python regroup.py --root <repo> --geo <geo> --freq <GHz> --out <prefix> [tol.py options]"""
from pathlib import Path
import os, sys, runpy
import numpy as np
from types import FunctionType
sys.path.insert(0, str(Path(sys.argv[sys.argv.index('--root') + 1]) / 'tools/GHOST'))
from ghost_backend.linalg import hierarchical as h
from ghost_backend.compressed import hmatrix as hm
DEG = float(os.environ.get('ORDER_DEG', '30'))
old = h.spatial_order
g = dict(old.__globals__)                    # isolate the recursive call so coordinates rotate once per ordering
split = FunctionType(old.__code__, g, old.__name__, old.__defaults__, old.__closure__)
g['spatial_order'] = split
def rotate_for_sort(coordinates, ids, leaf=128):
    xy = np.array(coordinates, copy=True); t = np.deg2rad(DEG); c, s = np.cos(t), np.sin(t)
    xy[:, :2] = xy[:, :2] @ np.array([[c, s], [-s, c]])
    return split(xy, ids, leaf)
hm.spatial_order = h.spatial_order = rotate_for_sort
runpy.run_path(str(Path(__file__).with_name('tol.py')), run_name='__main__')
