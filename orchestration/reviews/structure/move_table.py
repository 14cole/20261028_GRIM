"""Which files leave tools/GHOST for GRIM_Backend, and where each one goes."""
BACKEND = 'tools/GHOST/ghost_backend/'
CALCULATION = {
    'GRIM_Backend/assembly/calculation': (
        'assembly/workflow', 'assembly/contracts', 'assembly/preparation', 'assembly/mirrored_placements', 'assembly/inspector',
        'assembly/workload', 'assembly/pieces', 'assembly/ring_gaps', 'assembly/create_feature_manifest', 'assembly/place_features',
        'io/import_3d_reference', 'validation/feature_family', 'validation/reconstruction'),
    'GRIM_Backend/po/calculation': (
        'assembly/mesh_estimate', 'assembly/coated_skin', 'assembly/estimate_advice', 'assembly/ray_view', 'assembly/round_body'),
    'GRIM_Backend/geometry': (
        'geometry/surface', 'geometry/orientation', 'geometry/quality', 'geometry/exodus', 'geometry/frames'),
}
TESTS = ('test_assembly_features', 'test_assembly_grim', 'test_assembly_mesh', 'test_assembly_round_body', 'test_assembly_surface_files',
         'test_po_solver')
FILES = {f'{BACKEND}{name}.py': f'{folder}/{name.rsplit("/", 1)[-1]}.py' for folder, names in CALCULATION.items() for name in names}
FILES.update({f'tools/GHOST/tests/{name}.py': f'GRIM_Backend/tests/{name}.py' for name in TESTS})
# Names in import statements: ghost_backend.assembly.workflow -> GRIM_Backend.assembly.calculation.workflow
MODULES = {'ghost_backend.' + name.replace('/', '.'): folder.replace('/', '.') + '.' + name.rsplit('/', 1)[-1]
           for folder, names in CALCULATION.items() for name in names}
