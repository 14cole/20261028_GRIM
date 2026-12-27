"""The guides and the Windows workflow, run by move_edits.py. Texts move whole; only paths and "this package" change."""

# ---- the PO solver's method: a page of its own beside the guide of the tab ----------------------------------------

METHODS = 'tools/GHOST/NUMERICAL_METHODS.md'
text, crlf = read(METHODS)
mirrored = text.index('### Mirror images of points and lines\n')
estimate = text.index('### Body estimate from a mesh (PO Solver tab)\n')
after = text.index('### Conversion and historical compatibility\n')
assert mirrored < estimate < after
MIRROR, ESTIMATE = text[mirrored:estimate], text[estimate:after]
write(METHODS, text[:mirrored] + '''### Mirror images and body estimates

Mirror images of points and lines are described with the
[Assembly tab](../../GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md#points-and-lines-on-both-sides), the body
estimate from a mesh with the [PO Solver tab](../../GRIM_Backend/docs/PO_SOLVER_METHOD.md). Both are
calculated in `GRIM_Backend`, with the fields and solvers of GHOST.

''' + text[after:], crlf)

method = ESTIMATE
for old, new in (
        ('### Body estimate from a mesh (PO Solver tab)\n\n', '''# How the PO solver calculates

The [guide of the PO Solver tab](PO_SOLVER.md) says how to use it. This page has the formulas behind it
and the comparisons that its limits come from. The code is in `GRIM_Backend/po/calculation`, and
reads its meshes with `GRIM_Backend/geometry`.

## Bare metal

'''),
        ('#### Coated skin\n', '## Coated skin\n'),
        ('#### Checks and limits\n', '## Checks and limits\n'),
        ('#### Round body\n', '## Round body\n'),
        ('#### Azimuth steps and run time\n', '## Azimuth steps and run time\n'),
        ('skin returns, in the amplitude convention of this package,\n', "skin returns, in GHOST's amplitude convention,\n"),
        ('here as in the\nsolvers. Largest error of the average level in VV and HH against `solve_monostatic_rcs_bor` with\nthe same',
         "here as in\nGHOST's solvers. Largest error of the average level in VV and HH against GHOST's\n`solve_monostatic_rcs_bor` with the same"),
        ('(`outside` in\n`geometry/orientation.py`), so', '(`outside` in\n`GRIM_Backend/geometry/orientation.py`), so'),
        ('solution that is not part of this\npackage (EFIE', 'solution that is not part of\nGRIM (EFIE')):
    assert method.count(old) == 1, (method.count(old), old)
    method = method.replace(old, new)
write('GRIM_Backend/docs/PO_SOLVER_METHOD.md', method.rstrip('\n') + '\n')
swap('GRIM_Backend/docs/PO_SOLVER.md', ('''## Accuracy

Against exact solutions''', '''## Accuracy

[How the PO solver calculates](PO_SOLVER_METHOD.md) has the formulas and the comparisons behind these
numbers. Against exact solutions'''))

# ---- Assembly: mirror images, scripts and the checks of response files --------------------------------------------

GUIDE = 'GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md'
first = 'A point or line feature can count on the other side too, x to -x. The image of a\nline runs'
assert MIRROR.count(first) == 1
MIRROR = MIRROR.replace('### Mirror images of points and lines\n', '### How a mirror image counts\n').replace(first, 'The image of a line runs')
swap(GUIDE, ('\n## Point features\n', f'\n{MIRROR.rstrip()}\n\n## Point features\n'))

README = 'tools/GHOST/README.md'
text, crlf = read(README)
service = text.index('## Feature assembly service\n')
after = text.index('## Material and IBC files\n')
SERVICE = text[service:after]
tables = SERVICE.index('FREDDY nominal IBC and dielectric CSVs')
sidecar = SERVICE.index('Create and check a reviewed feature-response sidecar with:')
subtract = SERVICE.index('Use `python ghost_backend/data_tools/run_cli.py subtract')
assert tables < sidecar < subtract
write(README, text[:service] + '''## Feature assembly

`ghost_backend/assembly/` holds the fields of lines and points on a body and their coherent sum. GRIM's
Assembly tab places the parts, checks them and builds the vehicle with these fields. Its code is in
`GRIM_Backend/assembly`, and the
[Assembly workflow guide](../../GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md) describes how to use it.

''' + SERVICE[tables:sidecar] + SERVICE[subtract:] + text[after:], crlf)
moved = SERVICE[:tables] + SERVICE[sidecar:subtract]
for old, new in (
        ('## Feature assembly service\n\nThe GRIM Assembly form and automation wrapper both call\n'
         '`ghost_backend/assembly/workflow.py`. `ghost_backend/assembly/place_features.py` remains a thin\n'
         'settings-based wrapper for unattended work.',
         '## Scripts and response checks\n\nThe Assembly tab and a run without the GUI both call\n'
         f'`{HERE}workflow.py`. `place_features.py` in the same folder is a thin\n'
         'settings-based wrapper for unattended work.'),
        # The guide itself says this now, and lines are no longer drawn by hand.
        ('''The integrated tab supports editable placements, point rows/circles/polyline
patterns, line paths, explicit surface projection and normal derivation,
body-only baselines, exact stored-grid subsets, and body/feature/total response
comparison. Newly selected BoR bodies can generate their own bounded-error
shadow mesh. The integrated [Assembly workflow guide](../../GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md) describes the user workflow.
''', ''),
        ('Create and check a reviewed feature-response sidecar with:\n',
         'Create and check a reviewed feature-response sidecar with these commands, from the folder that\nholds `GRIM_Backend`:\n'),
        ('py ghost_backend/assembly/create_feature_manifest.py', f'py {HERE}create_feature_manifest.py'),
        ('The supplied ghost_backend/validation/reconstruction.py compares independent full-wave evidence; use its --help for the supported input format.',
         'The supplied\n`reconstruction.py` in the same folder compares independent full-wave evidence; use its `--help`\nfor the supported input format.')):
    assert moved.count(old) == (4 if old.startswith('py ') else 1), (moved.count(old), old)
    moved = moved.replace(old, new)
guide, crlf = read(GUIDE)
write(GUIDE, guide.rstrip('\n') + '\n\n' + moved.rstrip('\n') + '\n', crlf)

# ---- GHOST's own page, and GRIM's ---------------------------------------------------------------------------------

swap(README,
     ('| `ghost_backend/assembly/` | Feature placement, field combination, body estimates from a mesh, and assembly validation. |',
      '| `ghost_backend/assembly/` | Fields of lines and points on a body, and their coherent sum. |'),
     ('| `ghost_backend/geometry/` | Geometry loading, materials, mesh checks, rotation, sample geometries, and placement CSV templates. |',
      '| `ghost_backend/geometry/` | Geometry loading, materials, rotation, shadow tracing, and sample geometries. |'),
     ('| `ghost_backend/validation/` | Analytical references and runtime feature-comparison services. |',
      '| `ghost_backend/validation/` | Analytical references. |'),
     ('geometry operations, feature assembly, and run management.', 'geometry operations, feature fields, and run management.'))
swap('GRIM_Backend/docs/README.md', ('''override. Solver exports are routed into GRIM's existing dataset loader.
''', '''override. Solver exports are routed into GRIM's existing dataset loader.

The PO Solver and Assembly tabs have their calculations in `GRIM_Backend/po/calculation` and
`GRIM_Backend/assembly/calculation`, which use the solvers and fields of that backend.
'''))

# ---- the tests that need no window run on Windows as before -------------------------------------------------------

CI = '.github/workflows/ghost-2d-windows.yml'
paths = "      - 'tools/GHOST/**'\n"
swap(CI,
     (paths, paths + "      - 'GRIM_Backend/assembly/calculation/**'\n      - 'GRIM_Backend/po/calculation/**'\n"
                     "      - 'GRIM_Backend/geometry/**'\n      - 'GRIM_Backend/tests/test_assembly_*.py'\n", 2),
     ('          sparse-checkout: tools/GHOST\n', '          sparse-checkout: |\n            GRIM_Backend\n            tools/GHOST\n'),
     ('''        run: python -m unittest discover -s tests -v
''', '''        run: python -m unittest discover -s tests -v
      - name: Run the tests of the PO Solver and Assembly calculations
        if: success() || failure()
        working-directory: ${{ github.workspace }}
        run: >-
          python -m unittest -v
          GRIM_Backend.tests.test_assembly_features GRIM_Backend.tests.test_assembly_mesh
          GRIM_Backend.tests.test_assembly_round_body GRIM_Backend.tests.test_assembly_surface_files
'''))
