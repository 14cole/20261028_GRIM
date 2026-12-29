"""Do the hidden rims of two touching solids return like edges?  usage: po_joint_rims.py x [GHZ]     PO alone, looks 0 to 30 degrees from the nose"""
from po_assembled_outline import *
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; a = np.radians(np.arange(0, 31, 1.)); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1)
level = lambda T: 10*np.log10(4*np.pi*np.mean(np.abs(MeshBody(MeshShape(np.concatenate(T)), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2])**2, axis=0))
whole = level(cases['one solid']); touch = cases['nose and tube touch, other triangles']
def without(T, z=H): return T[~(np.abs(T[:, :, 2]-z) < 1e-9).all(axis=1)]                            # take the faces off that touch
for name, T in (('two solids that touch, other triangles', touch), ('the same without the two hidden faces at the joint', [without(t) for t in touch]), ('nose with a shoulder, 0.5 mm play', cases['nose with a shoulder, 0.5 mm play'])):
    print(f'{ghz:g} GHz, {name}: {" / ".join(f"{x:+.1f}" for x in level(T)-whole)} dB (first and second polarization) against the body in one solid')
