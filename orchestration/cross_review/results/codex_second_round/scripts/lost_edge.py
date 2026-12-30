"""lost_edge.py CHECKOUT CODEX_R11 CASE...: the right-angle edges that Codex's survey calls missing: is there an edge beside them?"""
import sys; sys.dont_write_bytecode = True
tree, codex = sys.argv[1:3]; cases = list(map(int, sys.argv[3:])); sys.path[:0] = [tree, tree+'/tools/GHOST']; sys.argv = ['x', tree]
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
sys.path.insert(0, codex); import shapes
for i in cases:
    t, tips, rot, move, info = shapes.fixture(i); p = t @ rot.T + move
    if info['binary32']: p = p.astype('f4').astype(float)
    shape = m.MeshShape(m.to_axis_frame(p)); edge = (shape.edges[..., [1, 2, 0]]-move)@rot; L = info['length_m']
    far = np.minimum(abs(tips[:, None]-edge).max(axis=(2, 3)), abs(tips[:, None]-edge[:, ::-1]).max(axis=(2, 3)))
    for k in np.flatnonzero(far.min(axis=1) > L*1e-6):
        a, b = tips[k]; way = b-a; length = np.linalg.norm(way); way /= length
        along = (edge-a)@way; off = np.linalg.norm(edge-a-along[..., None]*way, axis=2).max(axis=1)  # each edge's farthest corner from the line of the lost one
        near = np.flatnonzero((off < 1e-3) & (along.min(axis=1) < length) & (along.max(axis=1) > 0)); shares = [(round(float((min(along[j].max(), length)-max(along[j].min(), 0))/length), 3), round(1e3*float(off[j]), 3)) for j in near]
        turn = [round(float(np.degrees(shape.angles[j])), 1) for j in near] if hasattr(shape, 'angles') else [n for n in vars(shape) if 'ang' in n]
        print(f'case {i}: lost edge {1e3*length:.1f} mm long; edges within 1 mm of it (share of its length, mm away): {shares}; {turn}')
