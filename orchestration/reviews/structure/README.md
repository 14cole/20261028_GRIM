# Folders, unused code and duplicates

Measured on `main` 6c231f85, 2026-12-27. Nothing on `main` has been moved or removed; the owner decides.

## Where each tab lives today

| Tab | Window | Calculation | Runs without GRIM |
|---|---|---|---|
| GHOST | `tools/GHOST` | `tools/GHOST` | yes |
| FREDDY | `tools/FREDDY` | `tools/FREDDY` | yes |
| PO Solver | `GRIM_Backend/po` | **`tools/GHOST/ghost_backend/assembly`** (1,849 lines) | no |
| Assembly | `GRIM_Backend/assembly` | **`tools/GHOST/ghost_backend/assembly`** (9,678 lines) | no |
| PPT | `GRIM_Backend/reports` | `GRIM_Backend/reports` | no |
| Python | `GRIM_Backend/scripting`, small parts in `GRIM_Backend/ui` | `GRIM_Backend/scripting` | no |
| Plotting | `GRIM_Backend/ui`, `plotting`, `isar` | the same, and `datasets`, `io` | it is GRIM |

What the mixing of PO Solver and Assembly with GHOST costs:

- All 20 merges of PO Solver and Assembly updates so far changed files in `tools/GHOST`.
- GHOST writes a fingerprint of its solver files into the results of its batch and cluster runs (`solver_source_sha256`, `execution/provenance.py`). Every file of `ghost_backend/assembly` counts. 11 of the 20 merges changed the fingerprint although GHOST's 2-D and round-body solvers were not touched, so the same solve looks as if it came from another solver.
- 57 percent of GHOST's test lines (8,093 of 14,229) test PO Solver and Assembly.

## Proposed

- PO Solver and Assembly: calculation and tests move out of `tools/GHOST` into `GRIM_Backend/po`, `GRIM_Backend/assembly` and `GRIM_Backend/tests`.
- PPT and Python stay where they are. Beside GHOST and FREDDY they would look independent, but they cannot run without GRIM. Scripts that the Python tab has recorded name `GRIM_Backend.scripting`.
- `tools` stays for what runs without GRIM.

`cut.py` finds which files can move whole:

| To | Files of `tools/GHOST/ghost_backend` |
|---|---|
| `GRIM_Backend/po` | `assembly/{mesh_estimate,coated_skin,estimate_advice,ray_view}.py` |
| `GRIM_Backend/assembly` | `assembly/{workflow,contracts,preparation,mirrored_placements,inspector,workload,wings,wing_in_mesh,expand_wing_sections,create_feature_manifest,place_features}.py`, `io/import_3d_reference.py`, and the hidden page `ui/line_expansion.py`, which stays hidden |
| one place that both share | `geometry/{surface,orientation,quality,exodus,frames}.py`, and from `GRIM_Backend/assembly/workspace.py` the 3-D view |
| stay with GHOST | `assembly/{fields,line_expansion,components}.py`, which GHOST's own export needs, and the rest of `geometry` |

No file has to be split. One small function, `_check_grid_size`, moves to `fields.py` so that no import points the wrong way. With these files moved, 5 of the 20 merges would still have changed GHOST's code.

## Unused code

187 functions and classes that no part of the program, no test and no study names: [unused_code.md](unused_code.md), 3,754 lines, 4,135 with comments, blank lines and the imports that they needed. By area: GHOST 2,549 (531 of them in `assembly/fields.py`), FREDDY 377, Plotting's windows 326, ISAR 217, Assembly 155, all others 130.

Tried on Linux, in copies of `main`:

- Without all 187: all 78 test files pass (991 tests, 1 skipped).
- Ten of them are called by the probes in `orchestration/checks/probes` and by nothing else (`keep_for_probes.txt`). With these ten left in, all 14 probes pass, and all 2,330 recorded results are identical to `main`.

Besides, about 500 names are imported in a file that does not use them, and nobody fetches them from there (125 in `twod/solver.py` alone). Counted with `passed_on.py`, not tried.

## Whole files for the owner to decide

| Files | Lines | What they are |
|---|---:|---|
| `GRIM_Backend/isar/bpde.py`, `repeats.py` | 2,499 | Separating a support from the target, and comparing repeated measurements. No tab and no test uses them. The guide offers them for own scripts. |
| `tools/GHOST/ghost_backend/data_tools`, without `native_samples.py` | 2,409 | CEM Tools, a separate program with its own window and command line. It subtracts, joins, renames or converts whole folders of files; Plotting does this for the files that are selected. GHOST's batch runs sort their results into the folders `OPN` and `FRD` for it. **Better kept**, unless nobody uses it. |
| `tools/GHOST/ghost_backend/geometry/rotate_geo.py`, `GRIM_Backend/io/inspect_ss.py` | 363 | Two small stand-alone scripts: rotate a `.geo` file, which no tab can do, and print the header of an Xpatch file. **Better kept.** |
| `tools/GHOST/studies/fmm_backend` and `tests/test_twod_fmm_study.py` | 63 files | The finished study behind the fast multipole method, which is in GHOST itself. Its test takes two to four minutes of every test run. One file, `systems.py`, is also used by the study `corner_grading` and would move there. |
| `airfoil.geo` in the top folder | 1 file | A second copy of `tools/GHOST/ghost_backend/airfoil.geo`, which is the one that is read. |

## Duplicate code

Little: about 800 of 240,000 lines.

- The same word for word: 28 groups, 271 lines. The largest are GHOST's run drivers for this PC and for a cluster (`runs/local_*_driver.py`, `hpc/*_driver.py`), the lock files in `hpc/bundle.py` and `hpc/scheduler.py`, and four SHA-256 helpers. `material_columns.py` exists twice on purpose, because FREDDY and GHOST run alone.
- Nearly the same: 29 pairs. The largest are PPT's `build_azimuth_specs` and `build_elevation_specs`, `render` of the polar and the rectangular azimuth plot, the `.grim` and `.csv` batch writers in `io/batch.py`, and `_write_pio_batch` and `_write_ptm_batch`.

## Lists that are kept by hand

`GRIM_Backend/execution/diagnostics.py` checks at startup that all files are there. Its list holds 98 of 193 files, and none of the PO Solver tab. It also holds 68 short names of GHOST modules, of which 4 are used.

## Repeat the measurement

    python reach.py CHECKOUT unused.json --with-tests     # what nobody names; needs PySide6
    python prune.py CHECKOUT unused.json keep.txt         # takes it out of the checkout
    python lost_imports.py CHECKOUT --fix                 # imports of names that are gone
    python unimport.py CHECKOUT before.txt after.txt      # imports that became unused (ruff F401, concise)
    python passed_on.py CHECKOUT before.txt               # imports that nobody fetches from there
    python twins.py CHECKOUT twins.json 5                 # duplicates
    python cut.py CHECKOUT                                # imports that would point the wrong way
