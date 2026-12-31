"""MESH.npy GHZ OUT.npz [THREADS]: my own solver (mom.py, electric field equation, double precision) on a mesh along z."""
import sys, time, numpy as np
import places; import mom
from looks import looks_of, az, el, TURN
t, ghz = np.load(sys.argv[1]), float(sys.argv[2]); b = time.time(); m = mom.Mom(t, ghz, threads=int(sys.argv[4]) if len(sys.argv) > 4 else 4, most=16000); d, v, h = looks_of(az, el); F = m.fields(d @ TURN.T, v @ TURN.T, h @ TURN.T); np.savez(sys.argv[3], F=F, az=az, el=el, N=m.N); print(sys.argv[1], f'{m.N} unknowns, open sides {m.open}, fill {m.fill:.0f} s, solve {m.solve:.0f} s, all {time.time() - b:.0f} s', flush=True)
