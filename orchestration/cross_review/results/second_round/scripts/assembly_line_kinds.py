"""A 2-D file moved with Phase Center; a sheet without thickness; an inside-out mesh; noise in the mesh at elevation 0."""
import os, shutil
import numpy as np
from ref import *
from GRIM_Backend.assembly.headless import Vehicle, prepare_recipe
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import translate_phase_center
W = 'w13'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
azs = np.arange(1.3, 361, 7.); els = np.array([-62., -13, 7, 31, 83]); freqs = [3.]
Bf = np.zeros((len(azs), len(els), 1, 4), complex); Bf[..., :2] = 1e-9; write(f'{W}/body.grim', azs, els, freqs, Bf)
B = lambda f, phi, pol: B2fast(f, .003, (.004, .003), phi, pol); t = (.021, -.034); Boff = lambda f, phi, pol: B2fast(f, .003, (.004+t[0], .003+t[1]), phi, pol)
phi = np.arange(0, 180.1, 1.); some = np.arange(.25, 3.01, .25)
write2(f'{W}/gap.grim', phi, some, B, history='a coherent-subtract b'); write2(f'{W}/off.grim', phi, some, Boff, history='a coherent-subtract b')
g = RcsGrid.load(f'{W}/off.grim')
try: translate_phase_center(g, x_m=t[0], y_m=t[1], z_m=0.).save(f'{W}/moved.grim'); moved = True
except Exception as x: print('2-D file cannot be moved:', x); moved = False
def result(name, V):
    V.build(f'{W}/{name}.grim'); pols, F = read(f'{W}/{name}.grim')[3:]; return F-Bf[..., :len(pols)]
facet(f'{W}/box.facet', box(.5, 1.2, .3, n=2)); q = np.array([[-.2, -.3, .15], [.2, .4, .15]]); open(f'{W}/l.csv', 'w').write('x,y,z\n' + '\n'.join(','.join(map(str, p)) for p in q))
E = line_field([(q[0], q[1], np.array([0, 0, 1.]))], azs, els, freqs, B, True)
for name in ['gap'] + ['moved']*moved:
    V = Vehicle(f'{W}/body.grim', f'{W}/box.facet', units='meters'); V.add_line(f'{W}/{name}.grim', f'{W}/l.csv', correct_slant=True); print('line from', name, 'largest difference', np.abs(result('v_'+name, V)-E).max()/np.abs(E).max())
# an inside-out mesh
facet(f'{W}/inside.facet', box(.5, 1.2, .3, n=2)[:, ::-1])
for flip in (False, True):
    V = Vehicle(f'{W}/body.grim', f'{W}/inside.facet', units='meters', flip_normals=flip)
    try:
        V.add_line(f'{W}/gap.grim', f'{W}/l.csv', correct_slant=True); F = result(f'v_inside{flip}', V); print('inside-out mesh, flip', flip, 'difference', np.abs(F-E).max()/np.abs(E).max(), 'all dark' if np.abs(F).max() < 1e-12 else '', [w[:140] for w in prepare_recipe(f'{W}/v_inside{flip}.assembly.json').validation_warnings if 'normal' in w.lower() or 'inside' in w.lower() or 'lit' in w.lower()])
    except ValueError as x: print('inside-out mesh, flip', flip, 'refused:', str(x)[:200])
# a sheet: a fin at x = 0 on top of the box
fin = np.array([[[0, -.2, .15], [0, .2, .15], [0, .2, .4]], [[0, -.2, .15], [0, .2, .4], [0, -.2, .4]]]); facet(f'{W}/fin.facet', np.concatenate([box(.5, 1.2, .3, n=2), fin]))
paz, pel = np.arange(0, 361, 2.), np.arange(0, 90.1, 2.); pr = np.array([[.002, .001, .003], [-.001, .002, .001]]); pt = np.array([[[1, .4, .2], [.4, -.5, .3], [.2, .3, .8]]]*2)*1e-5*(1+.4j)
write(f'{W}/part.grim', paz, pel, freqs, dipoles(pr, pt, paz, pel, freqs)); d = looks(azs, els)[0]
def clear(P):   # rays from P over the box and past the sheet
    D = d.reshape(-1, 3); s = -P[:, None, 0]/D[None, :, 0]; y, z = P[:, None, 1]+s*D[None, :, 1], P[:, None, 2]+s*D[None, :, 2]
    hit = (s > 1e-9) & (np.abs(y) < .2) & (z > .15) & (z < .4)
    s2 = (.15-P[:, None, 2])/D[None, :, 2]; x2, y2 = P[:, None, 0]+s2*D[None, :, 0], P[:, None, 1]+s2*D[None, :, 1]
    return ~(hit | ((s2 > 1e-9) & (np.abs(x2) < .25) & (np.abs(y2) < .6)))
for side in (1., -1.):
    n = np.array([side, 0, 0]); q = np.array([[0, -.15, .2], [0, .17, .33]])
    m = 1500; u = np.linspace(0, 1, m+1)[:, None]; pts = q[0]+(q[1]-q[0])*u; mid = (pts[1:]+pts[:-1])/2; see = clear(mid + 1e-7*n)
    strength = line_field([(q[0], q[0]+(q[1]-q[0])*1e-3, n)], azs, els, freqs, B, True)[:, :, 0]/(np.linalg.norm(q[1]-q[0])*1e-3); k = 2*np.pi*3e9/C0; D = d.reshape(-1, 3)
    ph = np.exp(-2j*k*(D @ (q[0]+(q[1]-q[0])*5e-4))).reshape(d.shape[:2])[..., None]; L = np.linalg.norm(q[1]-q[0])/m
    E = strength*ph*((np.exp(2j*k*(mid @ D.T))*L*see).sum(0)).reshape(d.shape[:2])[..., None]
    open(f'{W}/s.csv', 'w').write('x,y,z,nx,ny,nz\n' + '\n'.join(','.join(map(str, (*p, *n))) for p in q))
    V = Vehicle(f'{W}/body.grim', f'{W}/fin.facet', units='meters'); V.add_line(f'{W}/gap.grim', f'{W}/s.csv', correct_slant=True); F = result('v_sheet', V)[:, :, 0]
    e = np.abs(F-E).max(-1)/np.abs(E).max(); print('line on side', side, 'of a sheet: largest difference', round(float(e.max()), 5), 'at', [(float(azs[a]), float(els[b])) for a, b in [np.unravel_index(e.argmax(), e.shape)]])
    P = np.array([[0, .05, .3], [0, -.1, .25]]); T = np.array([.1, .9, .3]); X = T-(T @ n)*n; X /= np.linalg.norm(X); Q = np.column_stack([X, np.cross(n, X), n]); see = clear(P + 1e-7*n); E = 0
    for i, p in enumerate(P): E = E + dipoles(p + pr @ Q.T, np.einsum('ia,nab,jb->nij', Q, pt, Q), azs, els, freqs, lit=(d @ n > 0) & see[i].reshape(d.shape[:2]))
    open(f'{W}/c.csv', 'w').write('x,y,z,nx,ny,nz,roll_x,roll_y,roll_z\n' + '\n'.join(','.join(map(str, (*p, *n, *T))) for p in P))
    V = Vehicle(f'{W}/body.grim', f'{W}/fin.facet', units='meters'); V.add_3d_part(f'{W}/part.grim', f'{W}/c.csv'); F = result('v_copies', V); e = np.abs(F-E).max((-1, -2))/np.abs(E).max(); print('copies on side', side, 'of a sheet: largest difference', round(float(e.max()), 5))
# a flat top that a file has a hair off level: STL with single precision, model turned by 0.0001 degree
B0 = np.zeros((4, 1, 1, 4), complex); B0[..., :2] = 1e-9; a0 = np.array([0., 90., 180., 270.]); write(f'{W}/b0.grim', a0, [0.], freqs, B0)
for axis in ([0, 1., 0], [1., 0, 0]):
    R = rot(axis, 1e-4); stl(f'{W}/hair.stl', box(.5, 1.2, .3, n=2) @ R.T); q = np.array([[-.2, -.3, .15], [.2, -.3, .15], [.2, .4, .15], [-.2, .4, .15], [-.2, -.3, .15]]) @ R.T
    open(f'{W}/h.csv', 'w').write('x,y,z\n' + '\n'.join(','.join(f'{v:.10g}' for v in p) for p in q)); V = Vehicle(f'{W}/b0.grim', f'{W}/hair.stl', units='meters'); V.add_line(f'{W}/gap.grim', f'{W}/h.csv'); V.build(f'{W}/hair.grim')
    F = read(f'{W}/hair.grim')[4]-B0; print('door on a top turned 0.0001 deg about', axis, 'elevation 0, VV dBsm at az 0, 90, 180, 270:', np.round(10*np.log10(4*np.pi*np.abs(F[:, 0, 0, 0])**2+1e-30), 1))
