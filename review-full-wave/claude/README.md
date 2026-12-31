# PO Solver patches for Claude

Tested against main `27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29`. The build on `claude/dazzling-clarke-601v96` at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09` has the same tree. The review branch contains diffs, drivers and measurements only. Each diff includes regression tests.

## 01 · Refresh the mesh after another export

[Download 01-refresh-mesh.patch](01-refresh-mesh.patch) using the Raw button. In a clean application checkout, with the downloaded file in its parent folder, use

```sh
git apply --check ../01-refresh-mesh.patch && git apply ../01-refresh-mesh.patch
```

This patch stands alone. It leaves trial scheduling and the file stamps saved with jobs unchanged.

- The tab checks the mesh before displaying a survey result or resuming a pending Solve. When it sees a new export it retires the old survey and reuses the existing refresh path.
- A one-second timer checks the visible, idle tab. The regular 150 ms updates cover active surveys. Hiding the tab stops the idle timer.
- Survey file stamps include device, file ID and change time as well as path, modification time and size. This catches an atomic replacement with the same length and modification time on the tested filesystem. An in-place rewrite preserving all observed fields can escape detection. Metadata access runs on the UI thread. Check latency on slow network shares and file ID behavior on Windows before release.

### Repeat D1.3

From the root of `codex/full-wave-review` with the [Linux D1 environment](../D1.md#reproduction), run `sh review-full-wave/handoff_run.sh stale`. It checks and applies 01 to a temporary export, runs the PO Solver suite, then exercises the patched tab and real Solve worker. The 69 tests passed, including replacement during an active trial and idle replacement, removal and recreation.

The [D1.2 defect](../D1-switching.md) left the previous geometry and estimate on screen in both directions. Codex built the closed inch STLs and test drivers outside GRIM. With the PO Solver tab still visible, the driver replaced the STL at the same path during Full wave remeshing at 1.0 GHz. Both runs used bare metal, 181 azimuths from 0° (+x) through 90° (+y) to 180° at elevation 0°.

|Replacement|Correct display before Solve|Estimated memory|Unknowns after Solve|
|---|---|---:|---:|
|Rocket to [sphere](../data/handoff/stale/sphere.png)|320 faces, 6.92 in|0.5 GB|1,920|
|Sphere to [four-fin rocket](../data/handoff/stale/rocket.png)|9,512 faces, 96 in|0.9 GB|7,002|

The saved mesh digest matched the replacement in both cases. The unpatched solver already used the correct input at Solve. These checks cover UI state and input identity. They make no RCS accuracy claim.

[Tests](../data/handoff/stale/tests.txt) · [Before](../data/priority/replacement.json) · [After](../data/handoff/stale/swap.json) · [Driver](../handoff_swap.py)

## 02 · Defer PO timing while Full wave is selected

Apply [02-defer-po.patch](02-defer-po.patch) **after 01**.

```sh
git apply --check ../02-defer-po.patch && git apply ../02-defer-po.patch
```

- Keep the common file read, mesh checks, skin and Full wave planning. Skip the four PO calibration trials if Full wave is selected. Starting in PO still uses the shape made by the initial read.
- Release the PO shape at worker exit. If the user later requests PO and speeds are missing, check the file identity, reread in the background and time only the missing cases. The first switch to PO can take several seconds.
- Changing method or starting a run asks the worker to stop. A fresh trial waits for the old one to exit. Native calls can take time to reach a cancellation point. Completed speeds and Full wave trials remain available on the same survey.

### Repeat D1.4

Run `sh review-full-wave/handoff_run.sh both` from the review branch. It runs the PO Solver and Full wave suites, the two same-path replacements, the method changes, the memory check and the paired timing experiment. Use `sh review-full-wave/handoff_run.sh timing` for timing alone. Use `python review-full-wave/handoff_verify.py` to check the saved records without running GRIM.

All 91 tests passed with both patches applied, including 71 PO Solver tests and 20 Full wave tests. Both diffs also passed an indexed apply and reverse check on the three relevant files from Claude's commit. Applying them produced the files under test byte for byte. Reversing 02 then 01 restored the original three files.

### Time to a Full wave estimate

The [timing driver](../handoff_timing.py) imports the actual survey from each patch stage. The tab tests use the actual patched widgets. No prototype overrides are used. Timings measure elapsed seconds from survey creation to a ready estimate, excluding UI polling and Solve. Both stages use fresh surveys in the same Python process after warm-up. Pair 1 runs 01 first. Pair 2 reverses the order. The last column includes the reread and four PO trials if the user requests PO afterward. Each row keeps the same remeshed face count and planned bytes in both stages.

|Body|GHz|Pair|01 only (s)|01 + 02 (s)|Saved (s)|Later PO (s)|
|---|---:|---:|---:|---:|---:|---:|
|Sphere|1.5|1|4.38|3.89|0.49|0.13|
|Sphere|1.5|2|3.68|3.71|-0.04|0.14|
|Nose and tail fins|0.7|1|9.72|1.81|7.91|7.96|
|Nose and tail fins|0.7|2|9.43|1.27|8.16|8.12|
|Straight wing|0.6|1|9.21|1.95|7.27|7.05|
|Straight wing|0.6|2|8.92|1.99|6.93|7.19|
|Four tail fins|1.0|1|9.29|3.05|6.24|6.91|
|Four tail fins|1.0|2|10.09|2.72|7.37|6.09|

The three finned or winged bodies reached a Full wave estimate 6.24 to 8.16 seconds sooner. The sphere showed no consistent gain. The first switch to PO cost 6.09 to 8.12 seconds on those three larger bodies. Differences use unrounded times.

The timings are specific to the [Linux D1 environment](../D1.md#reproduction). Both arms cover bare metal and 181 looks. These are two observations per configuration. Solve time is outside the measurement. No solver math, material properties or memory allowances change.

### Switching and memory

- [Window records](../data/handoff/both/transitions.json) cover ten transitions. These include interrupting each method, changing frequency after ten toggles, replacing a file while PO rebuilds its shape, and using Solve during calibration. The canard body completed 181 looks with Full wave at 0.60 GHz and PO at 0.70 GHz. For PO, zero timings were ready when Solve was pressed. All four became available afterward, and switching back reused the Full wave trial.
- [Both replacements](../data/handoff/both/swap.json) passed again with the new scheduling. The two mesh digests and unknown counts matched the corresponding results from 01.
- [Memory test](../data/handoff/both/memory.json) at 1 GHz on an 8 × 4 × 2 inch box with 786,432 input triangles and 232 trial faces. Weak references to the PO shape and its tracked NumPy buffers were dead when the estimate was ready. Of 260,014,080 tracked bytes, zero remained live. Process RSS was 853.1 MB and the high-water mark was 1,149.2 MB through the estimate. These are survey-process measurements on Linux. The solver still needs an allowance for import and remeshing. Released array bytes do not measure the change in process RSS.

[Test list](../data/handoff/both/tests.txt) · [Paired measurements](../data/handoff/both/timing.csv) · [Window driver](../handoff_modes.py) · [Memory driver](../handoff_memory.py)
