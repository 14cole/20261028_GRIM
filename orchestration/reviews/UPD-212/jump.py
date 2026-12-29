"""The level of a thin fin over frequency where my sweep shows its largest step.  usage: jump.py CHECKOUT ..."""
import subprocess, sys
from pathlib import Path
if len(sys.argv) > 2:
    for tree in sys.argv[1:]: subprocess.run([sys.executable, '-W', 'ignore', __file__, tree])
    sys.exit()
T = Path(sys.argv[1]); sys.path[:0] = [str(T), str(T/'tools/GHOST')]
exec((Path(__file__).parent.parent/'PO_thin_edges/rule_checks.py').read_text().split('\ndef run(parts):')[0])
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
r = .125*INCH; t = np.linspace(-np.pi/2, np.pi/2, 13); tri = closed(np.r_[np.c_[r*np.cos(t)-r, r*np.sin(t)-r*0], [[-8*INCH, r], [-8*INCH, -r]]], 0., 16*INCH)
f = np.linspace(18.4, 20., 17); a = np.radians([0., 7., 20., 40.]); got = MeshBody(MeshShape(tri), bounces=1).fields(np.c_[np.cos(a), np.sin(a), 0*a], f, workers=1)
print(T.name, 'radius', ' '.join(f'{r/(.299792458/x):.3f}' for x in f[[0, -1]]), 'wavelengths')
for i, deg in enumerate((0, 7, 20, 40)):
    for p, name in enumerate(('VV', 'HH')): print(f'  {deg:2d} deg {name}', ' '.join(f'{x:6.1f}' for x in 10*np.log10(4*np.pi*np.abs(got[i, :, p])**2+1e-12)))
