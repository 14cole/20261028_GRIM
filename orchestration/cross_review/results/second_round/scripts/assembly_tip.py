"""A copy exactly at the tip of a pointed or slender nose: which way does it point?"""
import os, sys, shutil, warnings
from pathlib import Path
import numpy as np
warnings.simplefilter('ignore'); from ref import write, facet, dipoles
from GRIM_Backend.assembly.headless import Vehicle, prepare_recipe
work = Path('tip').resolve(); shutil.rmtree(work, ignore_errors=True); work.mkdir()
def revolve(prof, sides):           # profile (r, y) from the rear to the nose, about the y axis
    a = np.linspace(0, 2*np.pi, sides, endpoint=False); ring = lambda r, y: np.stack([r*np.cos(a), np.full(sides, y), r*np.sin(a)], 1); tri = []
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        p, q = ring(r0, y0), ring(r1, y1); p2, q2 = np.roll(p, -1, 0), np.roll(q, -1, 0)
        if r1 > 0: tri += list(np.stack([p, q, q2], 1))
        if r0 > 0: tri += list(np.stack([p, q2, p2], 1))
    return np.array(tri)
az, el = np.arange(0, 360, 5.), np.array([-5., 0., 5.]); write(str(work/'body.grim'), az, el, [5.], np.full((len(az), 3, 1, 4), 1e-9+0j))
paz, pel = np.arange(0, 361, 5.), np.arange(0, 90.1, 5.); write(str(work/'rod.grim'), paz, pel, [5.], dipoles([[0, 0, .003]], [np.diag([1e-6, 1e-6, 4e-5])], paz, pel, [5.]))
noses = {'cone of 18 deg half angle': [(0, 0), (.1, 0), (.1, .5), (0, .5+.1/np.tan(np.radians(18)))]}
t = np.linspace(0, 1, 13)[1:]; R, Ln = .1, .5; rho = (R*R+Ln*Ln)/(2*R); x = Ln*t; noses['tangent ogive, 0.5 m long'] = [(0, 0), (.1, 0), (.1, .5)]+[(float(np.sqrt(max(rho**2-a*a, 0))+R-rho) if a < Ln-1e-9 else 0., .5+float(a)) for a in x]
u = np.linspace(0, np.pi/2, 13); noses['rounded nose, 0.3 m long'] = [(0, 0), (.1, 0)]+[(float(.1*np.cos(v)) if v < np.pi/2-1e-9 else 0., .5+.3*float(np.sin(v))) for v in u]
def direction(plan):
    for name in ('point_placements', 'point_records'):
        for row in getattr(plan, name, ()) or ():
            row = row if isinstance(row, dict) else vars(row)
            for key in ('aperture_normal', 'normal', 'outward'):
                if key in row: return key, np.asarray(row[key], float)
    return None, None
for name, prof in noses.items():
    for sides in (24, 72, 120):
        tri = revolve(prof, sides); facet(str(work/'n.facet'), tri); top = prof[-1][1]
        for given in ('', '0,1,0'):
            (work/'p.csv').write_text('x,y,z'+(',nx,ny,nz' if given else '')+f'\n0,{top:.9g},0'+(','+given if given else '')+'\n')
            v = Vehicle(str(work/'body.grim'), str(work/'n.facet'), units='meters')
            try:
                said = v.add_3d_part(str(work/'rod.grim'), str(work/'p.csv')); v.build(str(work/'out.grim')); plan = prepare_recipe(str(work/'out.assembly.json')).plan; key, d = direction(plan)
                if d is None: print(sorted(vars(plan))[:40]); raise SystemExit
                axis = d if abs(np.linalg.norm(d)-1) < 1e-6 else d/np.linalg.norm(d); off = np.degrees(np.arccos(np.clip(max(axis[1], axis[2]) if False else np.abs(axis).max(), -1, 1)))
                print(f'{name:28} {sides:4} sides, direction {"given 0,1,0" if given else "from the mesh":14}: "{said}" -> {key} {np.round(d, 3)}')
            except Exception as e: print(f'{name:28} {sides:4} sides, direction {"given 0,1,0" if given else "from the mesh":14}: stopped: {str(e).split(":")[-1][:150]}')
