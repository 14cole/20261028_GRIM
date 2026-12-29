"""A round part (60 mm rod standing on the skin) exactly at the tip of pointed noses, fine meshes: pointing along the axis is right."""
import os, shutil
import numpy as np
from ref import *
from GRIM_Backend.assembly.headless import Vehicle, prepare_recipe
W = 'w20'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assembly_round.py')).read(); rng = np.random.default_rng(1); exec(src[src.index("def revolve("):src.index("def report(")])
n = np.array([0, 0, 1.]); y = np.array([0, 1., 0]); paz, pel = np.arange(0, 361, 2.), np.arange(0, 90.1, 1.); s = np.linspace(0, .06, 13)
tens = lambda a: [1e-6*np.eye(3) + 3e-6*np.outer(a, a)]*13
write(f'{W}/part.grim', paz, pel, [5.], dipoles(s[:, None]*n, tens(n), paz, pel, [5.]))
az = np.arange(0., 181, 1.); Bf = np.full((181, 1, 1, 4), 1e-9+0j); write(f'{W}/body.grim', az, [0.], [5.], Bf); db = lambda x: 10*np.log10(4*np.pi*np.abs(x)**2+1e-30)
k = [90-80, 90-60, 90-40, 90-20, 90, 90+20, 90+40, 90+60, 90+80]
exact = dipoles(np.array([0, .6, 0]) + s[:, None]*y, tens(y), az, [0.], [5.]); print('right (along the axis): HH dBsm at -80 -60 -40 -20 0 20 40 60 80 deg from the nose:', np.round(db(exact[k, 0, 0, 1]), 1))
u = np.linspace(0, .3, 41); shapes = {'cone, 18 deg half angle': [(0, -.3), (.1, -.3), (.1, .3), (0, .6)], 'ogive': [(0, -.3), (.1, -.3)] + [(.1*(1-(x/.3)**2), .3+x) for x in u[:-1]] + [(0, .6)]}
for name, prof in shapes.items():
    facet(f'{W}/nose.facet', revolve(prof, 120))
    for what, cols, row in (('from the mesh', 'x,y,z', '0,.6,0'), ('from the mesh, roll given', 'x,y,z,roll_x,roll_y,roll_z', '0,.6,0,1,0,0'), ('given 0,1,0', 'x,y,z,nx,ny,nz,roll_x,roll_y,roll_z', '0,.6,0,0,1,0,1,0,0')):
        open(f'{W}/tip.csv', 'w').write(cols+'\n'+row+'\n')
        try:
            V = Vehicle(f'{W}/body.grim', f'{W}/nose.facet', units='meters'); said = V.add_3d_part(f'{W}/part.grim', f'{W}/tip.csv'); V.build(f'{W}/tip.grim'); F = read(f'{W}/tip.grim')[4]-Bf
            print(f'{name}, outward {what}: "{said}"\n   ', np.round(db(F[k, 0, 0, 1]), 1)); [print('    says:', w[:200]) for w in prepare_recipe(f'{W}/tip.assembly.json').validation_warnings if not w.startswith('body.grim') and not w.startswith('The body file')]
        except ValueError as x: print(f'{name}, outward {what}: stopped:', str(x)[:260])
