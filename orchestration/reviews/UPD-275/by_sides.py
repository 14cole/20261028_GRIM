"""by_sides.py: GRIM's full-wave solver on triangles whose sides are given (for plate_faces.py and finer_vehicle.py).

solved_with(mesh, coat, values, ghz, side) takes triangles in meters with the tab's axes, the number of each one's coating (0 is
metal), the impedances of the coatings in ohm and the side in wavelengths, and returns the field from nose to tail (+y to -y by
way of +x) at the elevations 0, 10, 20 and 30, (look, [VV, HH]), elevations first, the number of unknowns and the seconds.
"""
import time

ETA0 = 376.730313668
C0 = 299792458.0


def solved_with(mesh, coat, values, ghz, side):
    import numpy as np
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    begun = time.time()
    az, el = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -1.0), [0.0, 10.0, 20.0, 30.0]))
    a, e = np.radians(az), np.radians(el)
    frame = to_axis_frame(np.eye(3))
    looks = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1) @ frame
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(looks)])
    vertical = np.stack([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)], 1)
    level = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    turn = np.einsum("aix,bix->iab", own, np.stack([vertical, level]))
    skin = fw.skin_of(MeshShape(to_axis_frame(np.asarray(mesh, float))))
    if len(skin.faces) != len(mesh):
        raise ValueError("Some triangles of the mesh are left out, so the coatings would be on the wrong ones.")
    triangles = fw.even(skin._replace(coat=np.asarray(coat, np.int32)), side * C0 / ghz / 1e9)
    system = fw.System(triangles, ghz, fw.threads_here(), np.array([0.0, *(value / ETA0 for value in values)]))
    count = system.size
    system.fill()
    system.factor()
    got = system.fields(looks)[:, [0, 2, 2, 1]].reshape(-1, 2, 2)
    return np.einsum("iac,icd,ibd->iab", turn, got, turn)[:, [0, 1], [0, 1]], count, time.time() - begun
