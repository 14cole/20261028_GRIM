"""Reproduce the difference between the mesh preview and explicitly ungraded jobs."""
import json, sys
from pathlib import Path

main, geometry = map(Path, sys.argv[1:])
sys.path.insert(0, str(main.resolve() / 'tools/GHOST'))
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import MaterialLibrary, _mesh_wavelength_for_snapshot, _build_panels

snapshot = build_geometry_snapshot(*parse_geometry(geometry.read_text()))
materials = MaterialLibrary.from_entries(snapshot['ibcs'], snapshot['dielectrics'], base_dir=None)
rows = []
for freq, factor in ((5, 8), (5, 5), (15, 8), (15, 6)):
    wavelength, _, _ = _mesh_wavelength_for_snapshot(snapshot, materials, freq)
    snapshot['_2d_hp_coarsening'] = factor
    for grading in (False, True):
        with execution_scope(dict(basis_order=3, mesh_grading=grading)):
            panels = _build_panels(snapshot, .0254, wavelength, max_panels=100000,
                                   materials=materials, frequencies_ghz=[freq])
        rows.append(dict(freq=freq, factor=factor, grading=grading, panels=len(panels)))
print(json.dumps(rows, indent=2))
