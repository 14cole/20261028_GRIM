"""The texts that change with the move, run by move.py after the files are at their new places.

``swap``, ``read`` and ``write`` come from there. Every old text must be there exactly as often as said.
"""

# Two definitions that nothing uses, named only by their module's list of names.
WORKSPACE_LIST = [('''@dataclass(frozen=True)
class FeatureBuildResult:
    """Neutral result envelope returned by a future placement service."""

    name: str
    payload: object
    history: str = ""


''', ''), ('    "FeatureBuildResult",\n', '')]


def without_function(path, name):
    """The function ``name`` and its entry in ``__all__`` go."""
    text, crlf = read(path)
    start = text.index(f'\ndef {name}(') + 1
    end = text.index('\n\n\ndef ', start) + 3
    entry = f'    "{name}",\n'
    assert text.count(entry) == 1 and text.count(name) == 2
    write(path, (text[:start] + text[end:]).replace(entry, ''), crlf)


# ---- GHOST becomes importable once, for the packages that calculate with it ---------------------------------------

swap('GRIM_Backend/integrations/ghost.py', ('''    _assert_loaded_module_origins(backend)
    return module


def _load_workspace_class(''', '''    _assert_loaded_module_origins(backend)
    return module


def require_ghost(backend_path: str | os.PathLike[str] | None = None) -> None:
    """Make ``ghost_backend`` importable for GRIM's own calculations, those of the PO Solver and Assembly.

    Once it is, only an explicit ``backend_path`` is checked again: looking for every file takes a moment.
    """

    if backend_path is not None or "ghost_backend" not in sys.modules:
        load_ghost_module("ghost_backend", backend_path)


def _load_workspace_class('''))

# ---- the main window, and recipes without it ----------------------------------------------------------------------

swap('GRIM_Backend/ui/app.py',
     ('from GRIM_Backend.integrations.ghost import GhostIntegrationWidget, load_ghost_module\n',
      'from GRIM_Backend.integrations.ghost import GhostIntegrationWidget, require_ghost\n'),
     ('''                feature_service = load_ghost_module(
                    "feature_workflow", self.ghost_integration.backend_path
                )
                panel.set_service(feature_service)
''', '''                require_ghost(self.ghost_integration.backend_path)
                from GRIM_Backend.assembly.calculation import workflow

                panel.set_service(workflow)
'''))
swap('GRIM_Backend/assembly/headless.py', ('''    """Import the authoritative GHOST feature_workflow module."""

    from GRIM_Backend.integrations.ghost import load_ghost_module

    return load_ghost_module("feature_workflow", backend_path)
''', '''    """Import the module that checks and builds a vehicle, with the GHOST backend that it uses."""

    from GRIM_Backend.integrations.ghost import require_ghost

    require_ghost(backend_path)
    from GRIM_Backend.assembly.calculation import workflow

    return workflow
'''))

# ---- the Assembly tab: it opens without GHOST too, so it imports its calculations where it needs them -------------

LOADER = 'from GRIM_Backend.integrations.ghost import load_ghost_module\n'
swap('GRIM_Backend/assembly/skin_view.py',
     (LOADER + '\n', ''),
     ('''    skin = load_ghost_module("ghost_backend.geometry.orientation")
''', '''    from GRIM_Backend.geometry import orientation as skin

'''),
     ('kept[load_ghost_module("ghost_backend.geometry.orientation").drawn_once(corner[kept])]',
      'kept[drawn_once(corner[kept])]'))
text, crlf = read('GRIM_Backend/assembly/skin_view.py')
at = text.index('kept[drawn_once(corner[kept])]')
start = text.rindex('\ndef ', 0, at)                                    # the function that asks
end = text.index('"""\n', text.index('"""', start) + 3) + 4             # after its docstring
write('GRIM_Backend/assembly/skin_view.py',
      text[:end] + '    from GRIM_Backend.geometry.orientation import drawn_once\n\n' + text[end:], crlf)

swap('GRIM_Backend/assembly/interference.py',
     (LOADER, ''),
     ('''                self._service = load_ghost_module("assembly_inspector").ContributionInspector()
''', '''                from GRIM_Backend.assembly.calculation.inspector import ContributionInspector
                self._service = ContributionInspector()
'''),
     ('''            function = load_ghost_module("feature_family_validation").validate_study
''', '''            from GRIM_Backend.assembly.calculation.feature_family import validate_study
'''),
     ('SimpleNamespace(evaluate=function)', 'SimpleNamespace(evaluate=validate_study)'),
     ('''            metrics = load_ghost_module("assembly_inspector").interference_metrics(body, fields, gains)
''', '''            from GRIM_Backend.assembly.calculation.inspector import interference_metrics
            metrics = interference_metrics(body, fields, gains)
'''))
swap('GRIM_Backend/assembly/response_comparison.py',
     (LOADER, ''),
     ('''            self.known = key, load_ghost_module("assembly_inspector").part_cut(
                self.plan, frequency, elevation, self.cancel.is_set)
''', '''            from GRIM_Backend.assembly.calculation.inspector import part_cut
            self.known = key, part_cut(self.plan, frequency, elevation, self.cancel.is_set)
'''))
FORM_STATE = '''The physics and placement validation deliberately do not live here.
``FeatureWorkflowAdapter`` accepts the authoritative GHOST
``feature_workflow`` module (or a compatible injected service), while
``FeatureAssemblyFormModel`` keeps request construction testable without Qt or
GHOST on the import path.  The fixed CSV headers are mirrored here only so the
GUI can explain the contract and write blank templates before a backend is
connected; GHOST remains the authoritative parser.
'''
FORM_STATE_NOW = '''The physics and placement validation deliberately do not live here, but in
``GRIM_Backend.assembly.calculation``. ``FeatureWorkflowAdapter`` accepts its
``workflow`` module (or a compatible injected service), while
``FeatureAssemblyFormModel`` keeps request construction testable without Qt or
GHOST on the import path.  The fixed CSV headers are mirrored here only so the
GUI can explain the contract and write blank templates before a backend is
connected; ``workflow`` remains the authoritative parser.
'''
swap('GRIM_Backend/assembly/model.py',
     (FORM_STATE, FORM_STATE_NOW),
     ('# What ``ghost_backend.geometry.surface`` reads', '# What ``GRIM_Backend.geometry.surface`` reads'),
     ('''# Conservative operator-review thresholds mirrored from GHOST's Qt-free
# ``assembly_workload`` contract.''', '''# Conservative operator-review thresholds mirrored from the Qt-free contract
# in ``calculation/workload.py``.'''),
     ('''    Pass ``FeatureWorkflowAdapter.from_module(feature_workflow)`` to the panel.
''', '''    Pass ``FeatureWorkflowAdapter.from_module(workflow)`` to the panel.
'''),
     ('avoids importing GHOST from GRIM and', 'avoids importing GHOST here and'),
     ('f"GHOST {name} no longer matches the placement format "', 'f"{name} no longer matches the placement format "'),
     ('"""What ``ghost_backend.assembly.mesh_estimate`` stored', '"""What ``GRIM_Backend.po.calculation.mesh_estimate`` stored'),
     ('''        from GRIM_Backend.integrations.ghost import load_ghost_module
        counted = load_ghost_module("ghost_backend.assembly.mesh_estimate").what_is_counted(estimate)
        parts.append(f"{_ESTIMATED} {estimate.get('mesh', '')}: {counted}. "
''', '''        from GRIM_Backend.po.calculation.mesh_estimate import what_is_counted
        parts.append(f"{_ESTIMATED} {estimate.get('mesh', '')}: {what_is_counted(estimate)}. "
'''))
swap('GRIM_Backend/assembly/panel.py',
     (FORM_STATE, FORM_STATE_NOW),
     ('from ghost_backend.geometry.surface import TriangleSurface', 'from GRIM_Backend.geometry.surface import TriangleSurface'))
swap('GRIM_Backend/assembly/vehicle_builder.py',
     ('            from GRIM_Backend.integrations.ghost import load_ghost_module\n',
      '            from GRIM_Backend.geometry.surface import TriangleSurface\n'),
     ('''            surface = None if triangles is None else load_ghost_module(
                "ghost_backend.geometry.surface").TriangleSurface(
                    triangles, flip_normals=bool(values.flip_surface_normals))
''', '''            surface = None if triangles is None else TriangleSurface(
                triangles, flip_normals=bool(values.flip_surface_normals))
'''))
swap('GRIM_Backend/assembly/pieces.py',
     ('``ghost_backend.assembly.pieces``', '``GRIM_Backend.assembly.calculation.pieces``'),
     ('''    from GRIM_Backend.integrations.ghost import load_ghost_module

    return load_ghost_module("ghost_backend.assembly.pieces")
''', '''    from GRIM_Backend.assembly.calculation import pieces

    return pieces
'''))
swap('GRIM_Backend/assembly/gaps.py',
     ('``ghost_backend.assembly.ring_gaps``', '``GRIM_Backend.assembly.calculation.ring_gaps``'),
     ('''    from GRIM_Backend.integrations.ghost import load_ghost_module

    return load_ghost_module("ghost_backend.assembly.ring_gaps")
''', '''    from GRIM_Backend.assembly.calculation import ring_gaps

    return ring_gaps
'''))
# Named by nothing but its module's list of names.
swap('GRIM_Backend/assembly/workspace.py', *WORKSPACE_LIST)

# ---- the PO Solver tab: its page loads when the tab opens, and says so when GHOST is missing ----------------------

swap('GRIM_Backend/po/bounces.py',
     (LOADER, 'from GRIM_Backend.geometry.surface import read_surface_mesh\n'
              'from GRIM_Backend.po.calculation import ray_view\n'),
     ('''        self._view = load_ghost_module("ghost_backend.assembly.ray_view").RayView(
            load_ghost_module("ghost_backend.geometry.surface").read_surface_mesh(mesh),
            flip_normals=bool(flip), cancel_check=self._stop.is_set)
''', '''        self._view = ray_view.RayView(
            read_surface_mesh(mesh), flip_normals=bool(flip), cancel_check=self._stop.is_set)
'''))
swap('GRIM_Backend/po/runs.py',
     (LOADER, 'from GRIM_Backend.po.calculation.mesh_estimate import what_is_counted\n'),
     ('''        # The list tells it at each refresh, and the module takes a moment to load.
        self._counted = load_ghost_module("ghost_backend.assembly.mesh_estimate").what_is_counted(self.record)
''', '''        self._counted = what_is_counted(self.record)    # the list tells it at each refresh
'''))
swap('GRIM_Backend/po/workspace.py',
     ('``ghost_backend.assembly.mesh_estimate``', '``GRIM_Backend.po.calculation.mesh_estimate``'),
     (LOADER + 'from GRIM_Backend.po.bounces import BounceChoice, BounceRow, RaySurvey\n',
      'from GRIM_Backend.geometry.surface import read_surface_blocks\n'
      'from GRIM_Backend.po.bounces import BounceChoice, BounceRow, RaySurvey\n'
      'from GRIM_Backend.po.calculation import coated_skin, estimate_advice, mesh_estimate, round_body\n'),
     ('''        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        triangles, block, names = load_ghost_module(
            "ghost_backend.geometry.surface").read_surface_blocks(mesh)
''', '''        triangles, block, names = read_surface_blocks(mesh)
'''),
     ('self._shape = advice.shape_of(', 'self._shape = estimate_advice.shape_of('),
     ('self.round_body = load_ghost_module("ghost_backend.assembly.round_body").find_round_body(',
      'self.round_body = round_body.find_round_body('),
     ('''        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        for once''', '''        for once'''),
     ('''                    speed = advice.measured_speed(self._shape, coated=coated, bounces=1 if once else None,
                                                  cancel_check=self._stopped)
''', '''                    speed = estimate_advice.measured_speed(
                        self._shape, coated=coated, bounces=1 if once else None, cancel_check=self._stopped)
'''),
     ('''        share, self.square_meters, self.warnings, triangles, skin = load_ghost_module(
            "ghost_backend.assembly.mesh_estimate").coated_share(
                mesh, area, units, cancel_check=self._stop.is_set)
''', '''        share, self.square_meters, self.warnings, triangles, skin = mesh_estimate.coated_share(
            mesh, area, units, cancel_check=self._stop.is_set)
'''),
     ('''        # Loading them checks every backend module, 50 ms each time.
        self._rules, self._ghost = (load_ghost_module(f"ghost_backend.assembly.{name}")
                                    for name in ("estimate_advice", "round_body"))
''', ''),
     ('self._ghost.seconds_of(', 'round_body.seconds_of('),
     ('self._ghost.lines_of(', 'round_body.lines_of('),
     ('self._rules.in_words(', 'estimate_advice.in_words(', 2),
     ('''            load_ghost_module("ghost_backend.assembly.coated_skin").skin_impedance(
                coating, frequencies)
''', '''            coated_skin.skin_impedance(coating, frequencies)
'''),
     ('''        load_ghost_module("ghost_backend.assembly.mesh_estimate").check_estimate_grid(
            *(found[key] for key in self.axes))
''', '''        mesh_estimate.check_estimate_grid(*(found[key] for key in self.axes))
'''),
     ('load_ghost_module("ghost_backend.assembly.mesh_estimate").estimate_body_from_mesh(',
      'mesh_estimate.estimate_body_from_mesh('))

# ---- the calculations: their own texts, and the scripts among them ------------------------------------------------

METHOD = 'GRIM_Backend/docs/PO_SOLVER_METHOD.md'
HERE = 'GRIM_Backend/assembly/calculation/'
swap('GRIM_Backend/po/calculation/coated_skin.py', ('See "Body estimate from a mesh" in NUMERICAL_METHODS.md.', f'See {METHOD}.'))
swap('GRIM_Backend/po/calculation/mesh_estimate.py', ('See "Body estimate from a mesh" in NUMERICAL_METHODS.md.', f'See {METHOD}.'))
swap('GRIM_Backend/po/calculation/round_body.py', ('See "Round body" in NUMERICAL_METHODS.md.', f'See "Round body" in {METHOD}.'))
without_function(HERE + 'workflow.py', 'feature_response_physics_sha256')
for name in ('create_feature_manifest', 'place_features', 'import_3d_reference', 'feature_family', 'reconstruction'):
    swap(f'{HERE}{name}.py', ('''    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
''', '''    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import GRIM_Backend.assembly.calculation                # makes GHOST importable
'''))
swap(HERE + 'create_feature_manifest.py', ('validate_feature_reconstruction.py', 'reconstruction.py', 3))
swap(HERE + 'reconstruction.py', ('    python ghost_backend/validation/reconstruction.py\n', f'    python {HERE}reconstruction.py\n'))
swap(HERE + 'place_features.py',
     ('    python place_features.py\n', f'    python {HERE}place_features.py\n'),
     ('delegates to :mod:`feature_workflow`, which\n', 'delegates to :mod:`workflow`, which\n'),
     ('= "ghost_backend/results/', '= "tools/GHOST/ghost_backend/results/', 2),
     ('PROJECT_ROOT = Path(__file__).resolve().parents[2]', 'PROJECT_ROOT = Path(__file__).resolve().parents[3]'))
# The guide with that checklist is gone; the name of the setting says what to check.
swap(HERE + 'import_3d_reference.py',
     ('''# Set True only after completing FEATURE_VALIDATION_GUIDE.md's convention
# checklist. This is an attestation, not an automatic phase conversion.
''', '''# Set True only after checking that the external solve used the global origin,
# exp(+jwt) and radar V/H. This is an attestation, not a conversion.
'''),
     ('''            "Refusing to stamp coherent metadata. Complete "
            "FEATURE_VALIDATION_GUIDE.md, then set "
            "ATTEST_GLOBAL_ORIGIN_EXP_PLUS_JWT_RADAR_VH=True."
''', '''            "Refusing to stamp coherent metadata. Check that the external solve "
            "used the global origin, exp(+jwt) and radar V/H, then set "
            "ATTEST_GLOBAL_ORIGIN_EXP_PLUS_JWT_RADAR_VH=True."
'''))

# ---- the tests ----------------------------------------------------------------------------------------------------

for name, line in (('test_assembly_grim', ''), ('test_po_solver', 'import sys\n')):
    swap(f'GRIM_Backend/tests/{name}.py',
         ('Skipped where GRIM or Qt is not installed beside GHOST.\n', 'Skipped where Qt is not installed.\n'),
         ('''_ROOT = Path(__file__).resolve().parents[3]
if (_ROOT / "GRIM_Backend").is_dir() and str(_ROOT) not in sys.path:
    sys.path.append(str(_ROOT))
''', ''),
         *[(line, '')] * bool(line))
swap('GRIM_Backend/tests/test_po_solver.py',
     ('with mock.patch.object(po, "load_ghost_module") as loaded:',
      'with mock.patch("GRIM_Backend.integrations.ghost.discover_ghost_backend") as loaded:'),
     ('with mock.patch("GRIM_Backend.po.runs.load_ghost_module") as loaded:',
      'with mock.patch("GRIM_Backend.integrations.ghost.discover_ghost_backend") as loaded:'),
     ('mock.patch.object(page._rules, "in_words"', 'mock.patch.object(po.estimate_advice, "in_words"'))
swap('GRIM_Backend/tests/test_isar_body_frame.py',
     ('''        from ghost_backend.assembly import fields
        from ghost_backend.geometry.frames import to_axis_frame
''', '''        from GRIM_Backend.geometry.frames import to_axis_frame
        from ghost_backend.assembly import fields
'''))

# ---- which files must be there ------------------------------------------------------------------------------------

LISTS = 'GRIM_Backend/execution/diagnostics.py'
text, crlf = read(LISTS)
for short, path in (('assembly_inspector', 'assembly/inspector'), ('assembly_workload', 'assembly/workload'),
                    ('feature_library_contracts', 'assembly/contracts'), ('feature_preparation', 'assembly/preparation'),
                    ('feature_workflow', 'assembly/workflow'), ('frame', 'geometry/frames'),
                    ('mesh_quality', 'geometry/quality'), ('surface_mesh', 'geometry/surface')):
    line = f"    '{short}': '{path}.py',\n"
    assert text.count(line) == 1, line
    text = text.replace(line, '')
at = text.index('GHOST_SENTINELS = (')
end = text.index('\n)\n', at)
names = [line for line in text[at:end].split('\n')]
gone = {f'    "{old.removeprefix(BACKEND)}",' for old in FILES if old.startswith(BACKEND)}
kept = [line for line in names if line not in gone]
assert len(names) - len(kept) == 13, len(names) - len(kept)
text = text[:at] + '\n'.join(kept) + text[end:]
moved = [new.removeprefix('GRIM_Backend/') for new in FILES.values() if '/tests/' not in new]
moved += [f'{package.removeprefix("GRIM_Backend/")}/__init__.py' for package in ABOUT]
for package, before in (('assembly/calculation/', 'assembly/interference.py'), ('geometry/', 'integrations/__init__.py'),
                        ('po/calculation/', 'reports/__init__.py')):
    line = f'\n    "{before}",\n'
    at = text.index(line, text.index('GRIM_STARTUP_FILES = (\n')) + 1
    text = text[:at] + ''.join(f'    "{each}",\n' for each in sorted(moved) if each.startswith(package)) + text[at:]
write(LISTS, text, crlf)

# ---- GHOST's own packages, which now hold GHOST only --------------------------------------------------------------

swap('tools/GHOST/scripts/build_distribution.py',
     ("""                        'ghost_backend/twod/assembly/native/fmm_passes.c',
                        'ghost_backend/geometry/templates/point_features_template.csv'}
""", """                        'ghost_backend/twod/assembly/native/fmm_passes.c'}
"""))
swap('tools/GHOST/ghost_backend/hpc/runtime_snapshot.py',
     ('''    "geometry/templates/*.csv", "execution/DATACLASSES_LICENSE.txt",
''', '''    "execution/DATACLASSES_LICENSE.txt",
'''))
swap('tools/GHOST/pyproject.toml', (', "templates/*.csv"]', ']'))
swap('tools/GHOST/DISTRIBUTION.md',
     ('''The package builder retains the analytical cylinder/sphere references,
feature-comparison services, native sources, sample geometries and templates.''',
      '''The package builder retains the analytical cylinder/sphere references,
native sources and sample geometries.'''))

exec(compile((Path(__file__).resolve().parent / 'move_guides.py').read_text(encoding='utf-8'), 'move_guides.py', 'exec'))
