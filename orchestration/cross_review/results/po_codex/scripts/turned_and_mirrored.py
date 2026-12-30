"""turned_and_mirrored.py CHECKOUT CODEX_R11 CASE GHZ [finer=K] [bounces=N,...]: one of Codex's finned bodies as it is, mirrored, and turned by 33 degrees.
Levels at ten azimuths, 13 degrees up, and how far the other two are from them. The right answer is no difference at all.
CODEX_R11 is the folder PO_REVIEW_2/R11 of its second review (branch codex/po-review-2). finer=K: rays K times finer in every respect. bounces: 1, 2 or all."""
import sys, time
sys.dont_write_bytecode = True
import numpy as np
tree, shapes, case, ghz = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
finer = float(next((a[6:] for a in sys.argv if a.startswith('finer=')), 1))
bounces = [None if b == 'all' else int(b) for b in next((a[8:] for a in sys.argv if a.startswith('bounces=')), 'all').split(',')]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.fields import radar_frame_basis
sys.path.insert(0, shapes)
from shapes import fixture
if finer > 1:
    m._TUBES_ACROSS *= finer; m._MAX_TUBES = int(m._MAX_TUBES * finer ** 2 * 2); m._MAX_CARRIED = int(m._MAX_CARRIED * finer ** 2 * 2)
    m._MAX_BEND /= finer; m._MAX_FAN /= finer; m._HALVINGS += int(np.ceil(np.log2(finer))) ; m._PIECES_ACROSS *= finer; m._MAX_PIECES = int(m._MAX_PIECES * finer ** 2 * 2); m._MAX_TRACED = int(m._MAX_TRACED * finer ** 2 * 2)
AZ = np.array([11., 37., 79.5, 103., 161., 213., 250., 290., 325., 350.])
t = fixture(case)[0]


def level(xyz, az, limit):
    az = az % 360.
    order = np.argsort(az)
    d, P = radar_frame_basis(az[order], [13.], 90.)
    y = m.MeshBody(m.MeshShape(m.to_axis_frame(xyz)), bounces=limit).fields(d, [ghz], workers=1)[:, 0]
    H = y[:, [0, 2, 2, 1]].reshape(-1, 2, 2)
    f = np.einsum('nai,nab,nbi->ni', P, H, P)[np.argsort(order)]
    return f


a = np.radians(33)
Q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]])
db = lambda f: 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)
for limit in bounces:
    s = time.process_time()
    base, mirror, turn = level(t, AZ, limit), level((t * [-1, 1, 1])[:, ::-1], 180 - AZ, limit), level(t @ Q.T, AZ + 33, limit)
    print(f'case {case}, {ghz:g} GHz, {len(t)} triangles, bounces {limit}, {finer:g} times finer, {time.process_time() - s:.1f} s; most of a field moved: mirror {abs(abs(mirror) - abs(base)).max():.4f} m, turn {abs(abs(turn) - abs(base)).max():.4f} m')
    for p in (0, 1):
        print('  ' + ('VV', 'HH')[p] + ' base  ' + ' '.join(f'{x:7.2f}' for x in db(base[:, p])))
        print('     mirror' + ' '.join(f'{x:+7.2f}' for x in db(mirror[:, p]) - db(base[:, p])))
        print('     turn  ' + ' '.join(f'{x:+7.2f}' for x in db(turn[:, p]) - db(base[:, p])), flush=True)
