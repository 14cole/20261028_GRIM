"""Time and memory of a run with many frequencies.  usage: many_frequencies.py CHECKOUT SIDES FREQUENCIES [LOOKS] [WORKERS]"""
import resource, sys, time
from pathlib import Path
T = Path(sys.argv[1]); sys.path[:0] = [str(T), str(T/'tools/GHOST')]
import numpy as np
exec((Path(__file__).parent.parent/'PO_thin_edges/rule_checks.py').read_text().split('\ndef run(parts):')[0])
sides, many, looks, workers = int(sys.argv[2]), int(sys.argv[3]), int((sys.argv+['8'])[4]) if len(sys.argv) > 4 else 8, int(sys.argv[5]) if len(sys.argv) > 5 else 1
if __name__ == '__main__':
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    r, fillet, t = 4*INCH, .125*INCH, np.linspace(0, np.pi/2, 7)
    nose = [(4*INCH*np.sqrt(1-(1-x)**2)**1.0, (96-24*x)*INCH) for x in np.linspace(0, 1, 40)]
    line = nose+[(r, z*INCH) for z in np.linspace(71, 1, 80)]+[(r-fillet+fillet*np.cos(a), fillet-fillet*np.sin(a)) for a in t]+[(x*INCH, 0.) for x in np.linspace(3.5, 0, 8)]
    tri = turned(line, sides); az = np.radians(np.linspace(0, 170, looks)); at = np.c_[np.sin(az), 0*az, np.cos(az)]; peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6
    begun = time.time(); body = MeshBody(MeshShape(tri), bounces=1); ready = time.time()-begun; before = peak(); f = np.linspace(2., 18., many)
    begun = time.time()
    if hasattr(body, 'edges_at'):
        edges = body.edges_at(f); found = time.time()-begun; begun = time.time(); body.fields(at, f, edges=edges, workers=workers); print(f'  edges {len(edges.length)}, {edges.share.nbytes/1e6:.0f} MB, found in {found:.1f} s')
    else: body.fields(at, f, workers=workers)
    print(f'{T.name}: {len(tri)} triangles, {many} frequencies: ready {ready:.1f} s, {looks} looks {time.time()-begun:.1f} s, largest memory {before:.2f} -> {peak():.2f} GB (this process), {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1e6:.2f} GB (largest worker)')
