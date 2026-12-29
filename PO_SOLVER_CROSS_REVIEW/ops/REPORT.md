# Running a family of PO models

GRIM `14cole/20261028_GRIM`, `claude/dazzling-clarke-601v96`, commit `91c53fe8c1774ec8b623cfed70f16566618f332d`. Paths below are relative to `GRIM_Backend`. All eleven observations below are reproducible at this commit. Changes are scratch prototypes only.

**First protect the comparisons.** A surface tag can open a closed solid, two material assignments can silently become one, and reusing a saved short unit name can change the size of the vehicle. A comparison involving any of those changes is unreliable, even if the computation converges.

These are geometry and workflow tests by Codex. Independent checks use exact areas, edge incidence, unit conversions, file contents and the controls' actual state. Differences between two runs measure the consequences of a controlled change. They do not establish absolute electromagnetic accuracy. Angles are azimuth/elevation in degrees. Unless specified, use one bounce, bare metal, and a 0.30 × 0.20 m two-triangle plate in the xy plane at 10 GHz, 0/90, VV. At normal incidence the plate PO expression 4πA²/λ² gives 17.01870959 dBsm. Doubling area changes this by 6.02059991 dB. This closed-form check is exact within PO and has no discretization parameter.

## Reproduce

Use the pinned project's dependencies, with the checkout root and `tools/GHOST` on PYTHONPATH. In a separate writable copy of this folder run the following from a shell. Tested with Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and PySide6 6.11.1. All scripts use disposable inputs or the supplied example.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
python workflow_cases.py
python handoff.py
python half_face.py
python split_patch.py
python survey.py
python stepped.py
python read_benchmark.py
```

The workflow script writes `units.csv`. Included logs contain the trial output. No checks require editing GRIM.

## P-OPS1. One triangular shell removes a whole solid face

**High, wrong numbers, confirmed.** See `geometry/exodus.py:142–168,239–255`. Run `half_face.py`. The script builds a 0.30 × 0.20 × 0.125 m HEX8. One coplanar TRISHELL3 using nodes 5, 6, 7 names half the top as a separate, still bare, block. The reader groups triangle and quad, then drops the whole quad when any shell is present. Analytically the area must remain 0.245 m² with 0.060 m² on top. The reader returns 0.215 and 0.030 m² respectively. There are 11 facets and three unmatched edges instead of 12 and zero. GRIM gives a hole warning. This hole arose during import.

At 0/90, every co-polar result for one tagged half differs by more than 3 dB. The last column measures the untagged control below the 17.154342 dBsm maximum across these eight controls. Adding both shell halves restores the original levels within 0.000008 dB. The low-frequency controls have the usual small-body PO limitation.

| GHz | Pol | Untagged dBsm | One half dBsm | Change dB | Control below peak dB |
|---:|:---|---:|---:|---:|---:|
|1|VV|−3.828|−11.010|−7.182|20.982|
|1|HH|−4.482|−12.239|−7.757|21.637|
|3|VV|6.612|0.634|−5.978|10.543|
|3|HH|6.592|0.630|−5.962|10.562|
|6|VV|12.587|6.569|−6.018|4.568|
|6|HH|12.589|6.582|−6.007|4.566|
|10|VV|17.112|11.181|−5.930|0.043|
|10|HH|17.154|11.268|−5.887|0.000|

`split_patch.py` tests splitting the solid face along the shell diagonal before resolving ownership. All four corner choices recover 12 triangles, zero unmatched edges, 0.245 m² total and 0.030 m² assigned to the patch. The worst change from the plain solid is 0.00000384 dB over 32 levels. This prototype covers one flat linear face. Reject or explicitly resolve overlapping shells, curved faces and ambiguous nonconforming interfaces before generalizing.

## P-OPS2. Display names merge distinct blocks

**High, wrong numbers, confirmed.** See `geometry/exodus.py:202–205,231`, `po/workspace.py:90–100,979–986`, `po/calculation/mesh_estimate.py:1291–1302`. Run `workflow_cases.py`, function `exo`. Three non-touching, equal-area Exodus triangles with IDs 1, 2, 3 and labels “fin”, “fin”, “fin (1)” become “fin (1)”, “fin (2)”, “fin (1)”. The tab offers two keys and stores a 1/3 share for the first. Selecting it actually coats 2/3. For a 376.730313668 Ω resistive surface at the specified look, VV is −4.564915 versus +1.455685 dBsm for the intended single-block coating, a −6.020600 dB change. The latter is the only reference look. The direct area accounting follows from three 0.005 m² triangles. The matched coating leaves half the intended reflecting area. Use block IDs for material assignments, guarantee unique visible names and show actual per-block area. CAD re-export can renumber IDs, so require an explicit mapping when applying a configuration to a different mesh.

## P-OPS3. Saved unit aliases change the next run

**High, wrong numbers, confirmed.** See `geometry/frames.py:15–17`, `po/calculation/mesh_estimate.py:1554–1557,1641–1646`, `po/workspace.py:230–232,458–460,1357–1376`. Run `workflow_cases.py`, function `unit_and_handoff`. Save the plate in each accepted unit, open in a fresh tab, press Use these settings, and solve with the selected units. The original level equals the single-look reference for all nine units. For m, mm and ft the tab selects inches.

| Recorded key | Expected dBsm | Repeat dBsm | Change dB |
|---|---:|---:|---:|
|m|17.019|−46.788|−63.807|
|mm|17.019|73.212|+56.193|
|ft|17.019|−26.149|−43.167|

The expected scale change is 40 log₁₀(0.0254 / meters per source unit). The four full plurals round-trip. The aliases in and inch happen to give the right scale on a fresh tab but, like m, mm and ft, are absent from Assembly's unit choices. Canonicalizing new writes before solving restored all nine keys with 0.0000000 dB change and valid Assembly keys. Test persisted selections too. A script depending on the literal input spelling would see a changed output string.

## P-OPS4. Assembly pairs a saved result with a changed mesh

**High, workflow, confirmed.** See `po/workspace.py:1278–1281,1332–1361`, `assembly/model.py:522–542`, `assembly/vehicle_ui.py:948–980`, `assembly/panel.py:1627–1642`. Run `handoff.py` to exercise the real main window offscreen. Open a saved plate, replace its mesh under the same name with one twice as wide, then click Assembly. The SHA-256 no longer matches. The existing verified lookup returns no match, yet the Assembly response and mesh pickers contain both files and the preview updates. Re-solving the replacement independently yields 23.039310 dBsm versus 17.018710 in the saved response. This is a mismatch in inputs. The test did not execute a final Assembly calculation. Pass only digest-verified meshes and clear an unverified selection, including when the response path is reused. A geometrically identical file with different bytes would need explicit reselection.

## P-OPS5. Preserved timestamps defeat queue validation

**High, wrong numbers, confirmed for the guard.** See `po/surveys.py:17–26`, `po/runs.py:71–109`, `po/workspace.py:1081–1109`. Run `workflow_cases.py`, function `queued`. Queue settings for a 100 Ω coating, replace 100 with 300 at the 1 and 10 GHz CSV endpoints, then restore the original modification timestamp. The ordinary edit is detected. With identical size and timestamp the guard returns an empty name despite a changed SHA-256. Solving those same settings directly changes the only VV look from 12.294389 to −1.890264 dBsm, −14.184652 dB. No live worker race was needed or tested. Snapshot the mesh and each unique impedance table at enqueue or verify content and solve exactly the verified bytes. Budget extra storage and avoid reading large meshes on the UI thread.

## P-OPS6. Simultaneous new saves can overwrite each other

**High, lost work, confirmed.** See `po/runs.py:100–109`, `po/calculation/mesh_estimate.py:1396–1425`. Run `workflow_cases.py`, function `collisions`. Two solver workers target the same fresh result with plate runs at 1 and 2 GHz. A barrier immediately after both permission checks forces the vulnerable ordering. Both returned the same filename. Only 2 GHz survived in this trial. Either can win. The scratch prototype published completed same-filesystem staging files by exclusive hard link and retried a second name on conflict. Both frequency arrays survived under distinct names. Provide equivalent exclusive creation on unsupported filesystems. Handle explicitly approved overwrites separately under a lock with a content recheck.

## P-OPS7. Assembly can receive a run absent from the selected cut

**Medium, workflow, confirmed.** See `po/workspace.py:1278–1301`, `po/plot.py:203–226`. Run `workflow_cases.py`, function `cut`. Open two plate runs at 1 and 2 GHz, azimuths 0, 90 and 180, elevation 30. With both checked and the 2 GHz run marked, the 1 GHz cut contains only the first run. Plotting correctly receives only that run. Assembly emits the second. Deriving eligibility from the actual curves prevented that transfer and allowed it when the cut switched to 2 GHz. Recompute on axis, sample and polarization changes. This intentionally disables a transfer that presently works for checked but hidden runs.

## P-OPS8 through P-OPS10. Local speed and memory tests

**Medium, speed, confirmed for these workloads.** Timings use process CPU on a shared Linux host with one BLAS/OpenMP thread. They are isolated stages. Do not multiply them together or apply them to full solve time. The experiments are small and noisy. Timings of omitted modes, displayed plots for an entire session and production peak RSS remain unmeasured.

| Test and location | Original → prototype | Check and tradeoff |
|---|---|---|
|P-OPS8. `survey.py`, `po/workspace.py:90–123`. Supplied rocket.exo. Time one selected bare multi-bounce trial instead of precomputing all four modes. ABBA, two CPU times per method. |15.668 → 7.020 s mean, **2.23×** | Identical displayed geometry, normals, shares, open-part count, coarse limit and round profile. Original four timing trials cost 11.10–15.05 s combined. This is background work. A different mode needs a trial on demand. |
|P-OPS9. `workflow_cases.py`, function `exo`, `po/workspace.py:936–948,966–986`. Validate each successful file and frequency vector once per settings call across 32 blocks, same two-row CSV, 256 frequencies from 1 to 10 GHz. Seven calls per mode. |183.59 → 4.31 ms median, **42.56×** | Identical settings. 32 checks → 1. Standard deviations 53.70 and 14.25 ms. Scope reuse to one validation pass and retain block-specific diagnostics. The field solver already deduplicates files. |
|P-OPS10. `read_benchmark.py`, `po/runs.py:124–140`, `datasets/storage.py:481–486,528–557,618–621`. Synthetic 360 × 15 × 101 × 3 complex128 storage fixture with weak values and zeros, 23.47 MB compressed. Read power in 12-azimuth chunks. ABBA repeated three times. |0.4853 → 0.3505 s median, **1.38×**. Traced peak 80.25 → 41.10 MB, **49% lower**. | Every VV, HH and VH level equal, including negative infinity. Avoids making writable phase and power copies just to read levels. Retained allocations still about 13.15 MB per result. Verify lower-precision files and other storage representations separately. |

## P-OPS11. Timing trial rejects a usable stepped mesh

**Medium, workflow, confirmed.** See `po/calculation/estimate_advice.py:61–67,86–95`, `po/calculation/mesh_estimate.py:1175–1177`, `po/workspace.py:111–123,525–549,971–972`. Run `stepped.py`. A closed 1 m long, 0.10 m square prism has a 1 mm raised sleeve from 0.4 to 0.6 m along y, 44 triangles and zero open parts. The timing code builds edge weights at 17 frequencies, then passes all columns to a single-frequency trial. When a low step exists the calculated 17 values cannot fit one slot. No trial mode completed. The Qt tab displayed “The mesh cannot be used. could not broadcast input array from shape (17,) into shape (1,)” and blank dimensions, yet accepted the settings. A direct one-bounce solve gave 21.056690 dBsm at 10 GHz, 0/90, VV.

The scratch prototype limited the trial's weight columns to its frequency prefix. All four modes completed, the error cleared and the tab showed 0.102 × 1 × 0.102 m, as constructed. Keep this fix in the timing caller where the shorter band is a known prefix. Arbitrary frequencies require their own weights. Keep timing failures separate from geometry validation. This checks a usable path and the display, without making any accuracy claim for the prism.

## Recommended model comparison workflow

1. Before queuing, display dimensions in canonical units, skin area by block, the selected materials and the number of free boundary loops. Distinguish a deliberate nozzle opening from a missing skin by highlighting the boundary in the 3-D view. Avoid automatic hole filling.
2. Save one study definition listing model, mesh digest, block IDs and labels, material digests, frequency and look arrays, polarization, bounce and round-body settings, output name and solver revision. Preflight each variant's block mapping and queue in PO. Keep the mesh axes fixed.
3. Compare paired results at shared samples, with a separate table of level, signed difference and distance below the same reference peak for every look. Keep missing samples explicit. Preserve material colors and allow transfer only for visible, verified selections. Assembly continues to consume files.
4. Before ranking two variants, run the same geometry with a new mesh. If the difference between variants is comparable to the remesh change, treat their ordering as unresolved.

The broader study workflow above is a design recommendation. Only the individual checks and prototypes reported here were executed. Offscreen tests do not assess legibility, mouse manipulation or GPU rendering.
