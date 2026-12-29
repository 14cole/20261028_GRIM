"""coating_seam.py CHECKOUT GHZ [nose|tube]: where a coating ends on smooth skin, GRIM takes the seam for an edge in one plane, but measures the look from the first face alone. At a bend of the mesh the two faces lie in different planes. Here a round rocket 1.6 m long with an ogive nose, meshed in 5 to 40 steps, the nose (or the tube) coated with 150 + 60j ohm, 0 to 30 degrees off the nose, against GHOST's exact solution of the same body: as it is, and with both faces in the mean plane of the two."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree, ghz = sys.argv[1], float(sys.argv[2]); which = sys.argv[3] if len(sys.argv) > 3 else 'nose'; sys.path[:0] = [tree, tree+'/tools/GHOST']; name = tree.rsplit('/', 1)[-1]
from GRIM_Backend.po.calculation import mesh_estimate as m, round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
R, NOSE, L = .1, .4, 1.6; rho = (R*R+NOSE*NOSE)/(2*R); Z = np.array([[(150+60j)/376.730313668]])
def outline(steps): x = np.linspace(0, NOSE, steps+1); r = np.sqrt(rho**2-(NOSE-x)**2)+R-rho; r[0] = 0; return [(a, L-b) for a, b in zip(r, x)]+[(R, .6), (R, 0.), (0., 0.)]
def revolve(line, sides):
    turn = 2*np.pi*(np.arange(sides)+.3)/sides; ring = [np.stack([r*np.cos(turn), r*np.sin(turn), np.full(sides, z)], 1) for r, z in line]; out, which = [], []
    for k, (a, b) in enumerate(zip(ring, ring[1:])):
        for i in range(sides):
            j = (i+1) % sides
            for t in ((a[i], b[i], b[j]), (a[i], b[j], a[j])):
                if np.linalg.norm(np.cross(t[1]-t[0], t[2]-t[0])) > 1e-14: out.append(t); which.append(k)
    return np.array(out), np.array(which)
def mean_plane(e):
    faces = e.faces.copy(); flat = (np.abs(e.angle-np.pi) < 1e-9) & (e.skins[:, 0] != e.skins[:, 1]); mean = faces[flat].sum(1); faces[flat] = (mean/np.linalg.norm(mean, axis=1)[:, None])[:, None]; return e._replace(faces=faces), np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', e.faces[flat, 0], e.faces[flat, 1]), -1, 1))).max(initial=0)
angles = np.radians(np.arange(0, 30.01, .5)); az = .05; looks = np.stack([np.sin(angles)*np.cos(az), np.sin(angles)*np.sin(az), np.cos(angles)], 1); f = np.array([ghz]); db = lambda v: 10*np.log10(4*np.pi*np.maximum(np.abs(v)**2, 1e-30))
line = np.array(outline(40)); skin = np.where(np.arange(len(line)-1) < 40, 1, 0) if which == 'nose' else np.where(np.arange(len(line)-1) < 40, 0, 1)
true = db(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, skin, 1., 0., 48), looks, [ghz], impedance=np.r_[np.zeros((1, 1)), Z].astype(complex))[:, 0, :2])
for steps in (5, 10, 20, 40):
    t, k = revolve(outline(steps), 48); s = np.where(k < steps, 1, 0) if which == 'nose' else np.where(k < steps, 0, 1); body = MeshBody(MeshShape(t, skin=s), bounces=1); e = body.edges_at(f); mean, bend = mean_plane(e)
    if len(set(map(tuple, e.skins[e.skins[:, 0] != e.skins[:, 1]]))) != 1: print('edges between skins', np.unique(e.skins, axis=0))
    rows = []
    for text, edges in (('as it is', e), ('mean plane', mean)):
        v = db(body.fields(looks, f, impedance=Z, workers=1, edges=edges)[:, 0, :2]); rows.append(f'{text}: average off {10*np.log10((10**(v/10)).mean(0)/(10**(true/10)).mean(0)).round(2)} dB, median {np.median(np.abs(v-true), 0).round(2)}, within 3 dB {(np.abs(v-true) < 3).mean(0).round(2)}'); last = v if text == 'as it is' else last; other = v
    print(f'{name}, {ghz:g} GHz, {which} coated, {steps:2d} steps, bend at the seam {bend:.2f} deg | '+' | '.join(rows)+f' | the two differ by up to {np.abs(last-other).max():.1f} dB', flush=True)
