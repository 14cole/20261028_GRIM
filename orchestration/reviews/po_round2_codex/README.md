# PO Solver cross review 2

This branch holds independent tests and observations for [issue 81](https://github.com/14cole/20261028_GRIM/issues/81). All tests use the application at [c7edff98](https://github.com/14cole/20261028_GRIM/commit/c7edff98ee165cc1e925faa015015b7656e497e1). No application code changed.

**The 3 dB result is specific to the test object.** For the finer [R4](R4/README.md) sphere meshes, 672 of 1,536 PO samples and all 1,536 GHOST option samples were within tolerance. The grid has 16 distinct physical reference levels. The other samples check the same objects from different directions and polarizations. The exact references cover ideal conducting spheres only. No measured-data validation or accuracy guarantee for arbitrary shapes follows.

**Recognition can change under rotation.** In a separate [R11 test](R11_shapes/README.md), GRIM recognized a 528-triangle sphere before rotation and missed it afterward. The physical accuracy counts above apply to the specific meshes tested in their original orientation.

## Reports and supporting files

| Review | Coverage | Issue 81 |
| --- | --- | --- |
| [R1](R1/README.md) | Complex residuals over azimuth and frequency on one sphere | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203717705) |
| [R4](R4/README.md) | Two meshes and four sphere radii compared with the Mie series | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203565541) |
| [R5](R5/README.md) | Measurement provenance and reuse rights only | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203202540) |
| [R6](R6/README.md) | Twelve representations of the same sphere near the 3 dB boundary | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203647005) |
| [R7](R7/README.md) | False alarms and misses on four additional spheres | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203648106) |
| [R8](R8/README.md) | Unit spelling and selected-cut regression | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203523151) |
| [R8](R8_batches/README.md) | Zero-ohm input and 1,001-frequency batch boundaries | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203666064) |
| [R11](R11/README.md) | Five geometry import trials on 1,000 meshes, plus adverse controls | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203528055) |
| [R11](R11_shapes/README.md) | Round-body recognition on 1,000 additional shapes and 24 paired checks | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203831085) |
| [R12](R12/README.md) | Timing the window and file transfers using synthetic grids | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203529172) |
| [R13](R13/README.md) | Stale plots, mesh identity and loss of edits in the window | [Comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203301943) |

Each report includes a command to run from the repository root with the project dependencies. The review scripts create temporary fixtures. Several regenerate their own result tables and charts. Recorded CPU times and memory reflect a shared Linux guest.

## Reading the results

- A miss means absolute error strictly greater than 3 dB. Signed differences are test minus reference. No weak samples were dropped. The reports define the peak for each grid.
- The ideal sphere is rotationally invariant. Depth across frequencies and depth within a single azimuth cut therefore have different meanings. Correlated samples and deliberately chosen stress cases should not be pooled into a general success rate.
- The analytical references were evaluated by Codex outside GRIM. The reported numerical checks do not include physical measurement uncertainty.
- File and window checks establish data integrity or expose workflow problems. They cannot determine electromagnetic accuracy.

This is partial coverage. There is no coupled solver study (R2), wing treatment (R3), absorber validation (R9) or duct study (R10). The other reports state the controls actually run. No performance patch, physical design ranking, Windows benchmark or full application study is claimed.
