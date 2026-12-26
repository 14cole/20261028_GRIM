"""Finding 7: a metal sphere of triangles against my own exact series, for several finenesses and frequencies."""
import os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from scipy import special as sp
from tests.test_assembly_features import write_stl
from ghost_backend.assembly import mesh_estimate as m
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po import surveys
C = 299792458.


def exact(radius, f):
    x = 2*np.pi*f*radius/C; n = np.arange(1, int(x + 4.05*x**(1/3) + 40))
    j, y = sp.spherical_jn(n, x), sp.spherical_yn(n, x); jm, ym = sp.spherical_jn(n-1, x), sp.spherical_yn(n-1, x)
    h, hm = j - 1j*y, jm - 1j*ym
    a = (x*jm - n*j)/(x*hm - n*h); b = j/h                      # electric and magnetic modes of a conductor
    return 10*np.log10(np.pi*(C/(2*np.pi*f))**2*abs(np.sum((-1.)**n*(2*n+1)*(a-b)))**2)


def ball(splits, radius=1.):
    e = np.eye(3); t = np.array([[sx*e[0], sy*e[1], sz*e[2]] if sx*sy*sz > 0 else [sy*e[1], sx*e[0], sz*e[2]] for sx in (1,-1) for sy in (1,-1) for sz in (1,-1)])
    for _ in range(splits):
        a, b, c = t[:,0], t[:,1], t[:,2]; ab, bc, ca = [(p+q)/np.linalg.norm(p+q,axis=1)[:,None] for p,q in ((a,b),(b,c),(c,a))]
        t = np.concatenate([np.stack(x,axis=1) for x in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))])
    return radius*t


d = Path(tempfile.mkdtemp()); print('exact at 9 GHz', round(exact(1.,9e9),4), ' pi r^2', round(10*np.log10(np.pi),4))
for splits in map(int, sys.argv[1].split(',')):
    t = ball(splits); f = str(d/f's{splits}.stl'); write_stl(f, t)
    s = surveys.MeshSurvey(f, False) if False else None
    shape = m.MeshShape(t) if hasattr(m,'MeshShape') else None
    good = getattr(shape, 'good_to_ghz', None); good = good() if callable(good) else good
    names = [n for n in dir(shape) if 'good' in n or 'sag' in n]
    fr = tuple(float(x) for x in sys.argv[2].split(',')); start = time.time(); out = str(d/f'{splits}.grim')
    az = tuple(np.arange(0, 90, float(sys.argv[3])))
    el = tuple(float(x) for x in (sys.argv[4].split(',') if len(sys.argv) > 4 else ['0']))
    r = m.estimate_body_from_mesh(mesh=f, units='meters', frequencies_ghz=fr, azimuths_deg=az, elevations_deg=el, output_grim=out)
    g = RcsGrid.load(out); p = np.asarray(g.rcs_power)
    print(splits, 'splits', len(t), 'triangles', 'good to', good, names, r['warnings'], f'{time.time()-start:.0f} s')
    for i, x in enumerate(g.frequencies):
        print('   ', x, 'GHz', {str(n): [round(float(10*np.log10(p[:,e,i,k].mean())),4) for e in range(len(el))] for k, n in enumerate(g.polarizations) if str(n) in ('VV','HH')}, 'exact', round(exact(1.,x*1e9),4))
