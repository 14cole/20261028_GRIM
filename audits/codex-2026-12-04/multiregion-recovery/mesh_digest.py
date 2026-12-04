"""Rebuild the selected meshes from the literal input and stop before any matrix allocation."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
tree,geo,freq,coarsening=sys.argv[1:5]
sys.path.insert(0,str(Path(tree).resolve()/'tools/GHOST'))
from ghost_backend.execution import options
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod import solver
snapshot=build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
snapshot.update(_2d_hp_coarsening=float(coarsening),_2d_hp_refinements={})
out=[]
class MeshCaptured(Exception): pass
def capture(mesh,infos,notices):
    h=hashlib.sha256()
    for node in mesh.nodes: h.update(np.asarray(node.xy,dtype='<f8').tobytes())
    for e in mesh.elements:
        h.update(np.asarray(e.node_ids,dtype='<i8').tobytes())
        h.update(str(e.primitive_key).encode()+b'\0')
    out.append(dict(pol=pol,degree=degree,panels=len(mesh.elements),nodes=len(mesh.nodes),digest=h.hexdigest()))
    raise MeshCaptured
solver._qualify_panel_lengths=capture
for degree in (2,3):
    with options.execution_scope(dict(options.EFFICIENT_DEFAULTS,factorization='dense',mesh_strategy='local',basis_order=degree)):
        for pol in ('TE','TM'):
            try:
                solver.solve_monostatic_rcs_2d_single_polarization(geometry_snapshot=snapshot,frequencies_ghz=[float(freq)],elevations_deg=list(range(0,360,2)),geometry_units='meters',polarization=pol)
            except MeshCaptured:
                continue
            raise RuntimeError('Did not capture production panel geometry')
print(json.dumps(out,indent=2))
