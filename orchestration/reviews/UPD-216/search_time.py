"""search_time.py CHECKOUT [TRIANGLES ...]: how long the search for the round body takes on fine meshes, and its memory: a rocket of one solid, one with a tube and four fins of their own, and one whose fins are one solid with it. 3 m long, 0.1 m in radius."""
import os, resource, sys, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); tree = sys.argv[1]; sizes = [int(float(x)) for x in sys.argv[2:]] or [20_000, 200_000, 800_000]
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [tree, tree+'/tools/GHOST', here+'/../../cross_review/results/fifth_round/scripts/po_solids']; sys.argv = ['x', tree]
from bod import *
L, R, H = 3., .1, 2.6; nose = ogive(L, R, .4); print(TREE)
for wanted in sizes:
    sides = int(round((wanted/12)**.5))*2; step = L*2*sides/wanted; feet = [(sides//8+k*sides//4, row, .15, 0.) for k in range(4) for row in range(len(nose), len(nose)+max(1, int(.3/step)))]
    kinds = {'one solid': [rev([*nose, (R, 0), (0, 0)], sides, 3, step)],
             'nose, tube, four fins': [rev([*nose, (0, H)], sides, 3, step), rev([(0, H), (R, H), (R, 0), (0, 0)], sides, 9, step), *[fin(R, 45+90*k, z0=.05, root=.3, span=.15, thick=.004, tip=.15, sweep=.1, inside=-1e-5) for k in range(4)]],
             'fins one solid with it': [rev([*nose, (R, 0), (0, 0)], sides, 3, step, feet)]}
    for name, parts in kinds.items():
        t = np.concatenate(parts); shape = MeshShape(np.asarray(t, np.float32).astype(float)); begun = time.time(); body = rb.find_round_body(shape.triangles); took = time.time()-begun
        print(f'{len(shape.triangles):8,d} triangles, {sides:4d} sides, {name:24s} {took:6.1f} s, radius {1e3*body.outline[:, 0].max() if body else 0:.2f} mm, most memory of this run {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MB', flush=True)
