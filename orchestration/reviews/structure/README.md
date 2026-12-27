# Folders, unused code and duplicates

The owner asked on 2026-12-27 whether the tabs should have folders of their own, and for a look at unused and duplicate code. Both parts that the owner approved are done: [UPD-121](../UPD-121/README.md) removed the unused code, [UPD-122](../UPD-122/README.md) moved the calculations of the PO Solver and Assembly out of GHOST's folder.

## Where each tab lives

| Tab | Window | Calculation | Runs without GRIM |
|---|---|---|---|
| GHOST | `tools/GHOST` | `tools/GHOST` | yes |
| FREDDY | `tools/FREDDY` | `tools/FREDDY` | yes |
| PO Solver | `GRIM_Backend/po` | `GRIM_Backend/po/calculation` | no |
| Assembly | `GRIM_Backend/assembly` | `GRIM_Backend/assembly/calculation` | no |
| both | | `GRIM_Backend/geometry`: surface meshes, their quality and axes | no |
| PPT | `GRIM_Backend/reports` | `GRIM_Backend/reports` | no |
| Python | `GRIM_Backend/scripting`, small parts in `GRIM_Backend/ui` | `GRIM_Backend/scripting` | no |
| Plotting | `GRIM_Backend/ui`, `plotting`, `isar` | the same, and `datasets`, `io` | it is GRIM |

`tools` is for what runs without GRIM. PPT and Python stay in `GRIM_Backend`, because they cannot. Scripts that the Python tab has recorded name `GRIM_Backend.scripting`.

GHOST keeps `assembly/fields.py`, `line_expansion.py`, `components.py` and the shadow tracing in `geometry`, because its own programs use them. The PO Solver and Assembly import them from there. Nothing in GHOST needs the moved files.

What the mixing had cost: all 20 merges of PO Solver and Assembly updates up to `main` 6c231f85 changed files in `tools/GHOST`, and 57 percent of GHOST's test lines tested the other two tabs.

## What was removed

[removed_code.md](removed_code.md) lists it. All of it stays in the git history.

26 definitions that nothing uses are still there on purpose: [keep.txt](keep.txt) says why. Kept as well: CEM Tools (`tools/GHOST/ghost_backend/data_tools`), `rotate_geo.py` and `inspect_ss.py`, small programs of their own.

About 500 names are imported in a file that does not use them. Nobody fetches them from there. They do no harm and were left.

## Duplicate code

Little: about 800 of 240,000 lines, not worth a cleanup of its own.

- The same word for word: 28 groups, 271 lines. The largest are GHOST's run drivers for this PC and for a cluster (`runs/local_*_driver.py`, `hpc/*_driver.py`), the lock files in `hpc/bundle.py` and `hpc/scheduler.py`, and four SHA-256 helpers. `material_columns.py` exists twice on purpose, because FREDDY and GHOST run alone.
- Nearly the same: 29 pairs. The largest are PPT's `build_azimuth_specs` and `build_elevation_specs`, `render` of the polar and the rectangular azimuth plot, the `.grim` and `.csv` batch writers in `io/batch.py`, and `_write_pio_batch` and `_write_ptm_batch`.

## Repeat the measurement

    python reach.py CHECKOUT unused.json --with-tests     # what nobody names; needs PySide6
    python prune.py CHECKOUT unused.json keep.txt         # takes it out of the checkout
    python lost_imports.py CHECKOUT --fix                 # imports of names that are gone
    python unimport.py CHECKOUT before.txt after.txt      # imports that became unused (ruff F401, concise)
    python passed_on.py CHECKOUT before.txt               # imports that nobody fetches from there
    python twins.py CHECKOUT twins.json 5                 # duplicates
    python cut.py CHECKOUT                                # imports that would point the wrong way
    python ../../checks/names.py CHECKOUT                 # every import and every module.name exists
    python removed.py BEFORE AFTER OUT.md                 # what a change took out, from two commits
    python move.py CHECKOUT                               # the move itself, from main 8ff791bb
