"""Time and memory of a PO run with more pieces of skin than are traced, all bounces, one process.

usage: run_time.py CHECKOUT [GHZ] [LENGTH]        a rocket with four fins, 96 sides, 120 looks at elevation 0
"""
import resource, sys, time
from pathlib import Path
root = Path(sys.argv[1]).resolve(); ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 10.; length = float(sys.argv[3]) if len(sys.argv) > 3 else 3.2
sys.path[:0] = [str(root), str(root/'tools'/'GHOST'), str(Path(__file__).resolve().parents[2]/'cross_review/results/second_round/scripts')]; sys.argv = [sys.argv[0], 'x']
import numpy as np
from po_bodies import rocket, rot
from GRIM_Backend.po.calculation import mesh_estimate as me
T, line, n = rocket(sides=96, fins=4, L=length, R=.1, nose=.4, step=.05); T = T@rot((0, 0, 1), 3.).T
az = np.radians(np.linspace(0, 180, 120)); looks = np.stack([np.sin(az), 0*az, np.cos(az)], 1)
begun = time.time(); shape = me.MeshShape(T); made = time.time()-begun
for bounces in (1, None):
    begun = time.time(); body = me.MeshBody(shape, bounces=bounces); built = time.time()-begun
    begun = time.time(); F = body.fields(looks, np.array([ghz]), workers=1); spent = time.time()-begun
    print(f'{root.name}: {len(T)} triangles, {len(body._group)} pieces, {len(body._traced)} traced, bounces {bounces}: body {built:.1f} s, 120 looks {spent:.1f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MB', flush=True)
