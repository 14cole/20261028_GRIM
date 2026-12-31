# D1.2 · Mesh replacement and timing in the PO Solver tab

**The merged build showed the previous mesh and its estimate in both directions when an STL was replaced during remeshing. Solve used the replacement in both cases.** Refresh the survey before displaying its result. The timing change can be considered separately.

## Reproduce the defect

Use `sh review-full-wave/survey_run.sh replacement` from `codex/full-wave-review`. The [driver](D1_switch.py) opens the actual PO Solver widget in offscreen Qt on Linux. It selects Full wave at 1.0 GHz with bare metal, inches, 181 azimuths from 0° (+x) to 180° via 90° (+y), elevation 0°. [Codex's closed STLs](inputs.py) are a 96-inch four-fin rocket and a 6.92-inch sphere.

1. Load one STL. While the Full wave trial runs, atomically replace the selected file with the other STL at the same path. Keep the tab in focus. The driver samples the worker stack to locate the active trial. In all four recorded tests the worker was in `full_wave.even`.
2. Let the survey and the tab's polling timer stop. Record the displayed geometry, time and memory. Check the survey's saved file metadata against the current STL.
3. Press Solve without reselecting the file. Read the result file and compare its stored mesh SHA-256 with the replacement's digest.

|Replacement now on disk|Shipped display|Prototype display|Unknowns saved in both solves|
|---|---|---|---:|
|Sphere, 320 faces|[Rocket, about 30 s, 0.9 GB](data/priority/shipped-sphere.png)|[Sphere, a few seconds, 0.5 GB](data/priority/prototype-sphere.png)|1,920|
|Rocket, 9,512 faces|[Sphere, a few seconds, 0.5 GB](data/priority/shipped-rocket.png)|[Rocket, about 30 s, 0.9 GB](data/priority/prototype-rocket.png)|7,002|

[All four runs and input digests](data/priority/replacement.json). The numbers in this table are **pre-run estimates**. The checks cover file identity and workflow. No RCS values are compared.

**Cause.** At [27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29](https://github.com/14cole/20261028_GRIM/commit/27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29), [the timer](https://github.com/14cole/20261028_GRIM/blob/27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29/GRIM_Backend/po/workspace.py#L518-L570) refreshes the view and stops when the surveys finish. It can display data from a completed worker without rechecking whether the file has changed. [Solve](https://github.com/14cole/20261028_GRIM/blob/27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29/GRIM_Backend/po/workspace.py#L1129-L1141) calls the file check again. This explains why the result file had the right mesh.

**Remedy tested.** Check the active survey against its path, file size and modification time before accepting its estimate. If it changed, discard the survey and refresh the files. The [external prototype](priority_survey.py) reuses GRIM's file check. This covers changes detected during the survey or on another refresh. After an idle survey, another event must trigger a file check. A rewrite preserving both size and timestamp can evade the metadata check. The digest check here verifies saved results independently.

## Method switches and memory

[The earlier timing test](RECORD.md#time-to-a-full-wave-estimate) showed that deferring four PO timing trials can shorten the wait for a Full wave estimate. Its first prototype retained the PO geometry until PO was requested. This second prototype drops the shape after the common checks when Full wave is selected. If the user later chooses PO, it rebuilds the shape from the checked file. It cancels superseded work at existing cancellation points and waits for the worker to exit before restarting. A method change during a native call can still take time to take effect.

**Switch tests.** The [driver](D1_modes.py) checks the current file, expected method, planned memory, cache and worker state. It changes files during reading and PO timing, changes methods during both trials, calls PO after releasing its shape, returns to cached Full wave, toggles ten times and changes frequency, replaces the file during a deferred reread, and starts Solve during calibration. In the [nine recorded checks](data/priority/transitions.json) the final selection was honored. The final canard run at 0.60 GHz completed 181 looks, and the survey resumed. Old surveys checked by weak reference were collectible. This is a finite set of event sequences.

**Memory.** Fresh Linux processes imported 8 × 4 × 2 inch closed boxes at three tessellation densities. Both variants defer PO. The baseline is the first review prototype. Savings relative to shipped GRIM remain unmeasured. The same face counts and planned bytes resulted in every pair. All numbers below are decimal MB. Each pair is retain → release.

|Input triangles|Live PO shape buffers at estimate|Resident process at estimate|Peak through estimate|
|---:|---:|---:|---:|
|49,152|16.3 → 0|228.9 → 227.6|310.3 → 309.3|
|196,608|65.1 → 0|411.1 → 415.2|492.9 → 496.9|
|786,432|260.0 → 0|996.3 → 885.6|1,147.6 → 1,150.9|

[Memory data](data/priority/memory.csv) · [Box generator and measurement](D1_memory.py)

Weak references tracked the owning NumPy buffers reachable through the PO shape fields. The released shape and tracked buffers were gone when the estimate was available. The survey still needs the display geometry and Full wave skin. Linux VmRSS includes allocator reuse and other state. VmHWM measures the process high-water mark through the estimate. The largest box dropped about 111 MB of resident memory at that point. The peak occurred during import and barely changed. **Keep the import memory allowance.** These measurements cover the survey process, excluding a subsequent LU solve.

## Repeat

Use the [D1 environment](D1.md#reproduction). The [runner](survey_run.sh) extracts the pinned merge into a disposable directory. Only the review scripts, screenshots and data live on this branch. The earlier test archive at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09` has the [same Git tree](RECORD.md#which-code-reached-main).

- `sh review-full-wave/survey_run.sh` runs all three checks and verifies the data.
- Append `replacement`, `switches` or `memory` to repeat one experiment.
- Append `verify` to [check the stored evidence](verify_survey.py) with Python and Pillow, without launching the application.

The drivers and prototype were built by Codex outside GRIM. Tests used the native Linux libraries and Qt's offscreen platform. No Windows desktop, file dialog or live CAD application was involved.
