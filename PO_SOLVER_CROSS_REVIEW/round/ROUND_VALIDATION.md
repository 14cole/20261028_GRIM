# Round-body accuracy and repeated-solve experiment

Commit `91c53fe8c1774ec8b623cfed70f16566618f332d`. The scripts run outside the repository. They call the actual `estimate_body_from_mesh` path, including STL parsing, validation, automatic extraction, the two PO field calculations, GHOST, coordinate conversion and writing a .grim file. Both modes used the default bounce policy and model parameters. I forced one worker, observed component timers and copied intermediate fields for comparison. The reference calculation is independent of the repository.

## Repeat the tests

Use the project dependencies and Python 3.12, NumPy 2.3.5 and SciPy 1.17.0 for the closest match. Set `PYTHONPATH` to include the checkout root and its `tools/GHOST` directory. From this directory run the following in Bash.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python make_reference.py
python validate_round.py
python summarize.py
python cache.py
python cache_repeat.py
python summarize_timings.py
```

The three `ref_*.npy` files are included, so the first step is optional. Its calculation was performed in the earlier independent review and its source consolidated into `make_reference.py`. It rechecks both sphere boundary conditions against the Mie series and regenerates the capsule references and their next-coarser values with a method of auxiliary sources. The final absolute differences between refinements were at most 0.0065, 0.0042 and 0.0052 dB on short PEC, short with surface impedance and long PEC respectively. Those changes estimate numerical uncertainty on this sample, without bounding systematic errors. The 40 mm radius sphere test gave under 1e-12 dB disagreement in both polarizations at 11 aspects and 1, 5 and 10 GHz using 72 meridian points. The sphere and capsule full-wave code uses NumPy and SciPy only.

## Interpretation

All capsule meshes have the symmetry axis along CAD y. The short capsule is a 0.16 m long cylinder with hemispherical ends of radius 0.04 m, 0.24 m overall. The coated one uses a constant normalized surface impedance 0.4 + 0.15i on all faces. The long capsule is a 1.35 m cylinder with 0.075 m end radii, 1.50 m overall. All 14 azimuths per case at each frequency are listed in the CSVs. Elevation is zero. For a body of revolution these sample angles from broadside to axial incidence. A simple azimuth sweep at nonzero elevation would also mix the received polarization basis. These fixtures do not validate fin coupling, side openings, cavity modes or physical multilayers.

The CSVs `short.csv`, `coated.csv` and `long.csv` give one line for each angle, frequency and co-polar channel. Each has the reference dBsm, depth below the maximum reference across the case, calculated dBsm, signed error, absolute complex-amplitude error in meters, and wrapped phase error. The `ghost` column is the GHOST contribution captured from the hybrid calculation. It uses the extracted outline and is not an independent reference. The `hybrid` column is read back from the actual .grim file. The .npz files contain the complex fields before summarization. The `summary.csv` gives per-frequency counts, average and 95th-percentile absolute errors and worst looks. Raw wall times and warnings are in the JSON files. Peak RSS there is a process high-water mark covering both modes and earlier cases.

## Accuracy and time results

| Body | Triangles | GHz | Samples outside ±3 dB, PO → hybrid | Maximum absolute error, PO → hybrid | Wall seconds, PO → hybrid |
|---|---:|---|---:|---:|---:|
| Short PEC |130,560|1, 5, 10|18 → 0 of 84|14.894 → 0.389 dB|10.34 → 40.91|
| Short coated |130,560|1, 5, 10|23 → 0 of 84|14.935 → 0.107 dB|9.38 → 94.08|
| Long PEC |73,536|1, 3|8 → 0 of 56|10.624 → 0.279 dB|23.15 → 135.60|

All 49 PO misses occurred at 1 GHz. The 95th percentile absolute error across all 224 samples was 9.803 dB with PO and 0.060 dB with hybrid. Maximum absolute wrapped phase error decreased from 166.85° to 2.27°. The 1.50 m model at 65/0, 1 GHz, VV had a reference of −27.155 dBsm and gave −16.531 in PO and −27.433 in hybrid. The round-only GHOST field and the final hybrid field differed by at most 0.033 dB in the three cases. That small difference is the residual of subtracting a PO solve of a reconstructed body from the PO solve of the input mesh. No length-only rule can predict all of this. The long PEC fixture is just over five wavelengths in length at 1 GHz and still has a radius of only 0.25 wavelength.

These elapsed times are observations from one pass per case on a shared four-CPU Linux host. Other jobs were active and CPU contention varied. They include model loading, setup, solver and writing, excluding generation of the ASCII mesh and loading the output. The GHOST phase alone took 19.65, 66.39 and 106.11 s in order, with body identification taking 9.85, 14.04 and 13.84 s. In particular, field integration is only a fraction of the small-look wall time on highly tessellated bodies. These results do not isolate a cost ratio attributable to material type.

## Cache scope and validation

The prototype in `cache.py` is a one-entry in-memory memoization around `ghost_backend.bor.dispatch.solve_monostatic_rcs_bor`, called by `GRIM_Backend/po/calculation/round_body.py` at lines 788–802. The entry key is the pinned revision plus the canonical JSON of all actual positional and keyword arguments except the abort event. It includes the centered simplified meridian, segment definitions and sampling density, every impedance row actually used there, geometry units, frequency, angles requested from GHOST and worker setting. It checks cancellation and copies results around cache insertion and retrieval. The harness redoes extraction, the whole-mesh and isolated-body PO terms, coordinate transformations, phase translation and file writes. This avoids assuming that a similar-looking mesh has the same geometry or that the isolated PO subtraction is reusable. In particular `mesh_estimate.py` at 1491–1516 uses visibility and low-step information from the complete body.

The two tested variants use the supplied `rocket.exo` in inches, bare nose and center body, 1 GHz, all 14 azimuths and zero elevation. Only the fin material changes, between `dielectric_100mil.csv` and `magnetic_100mil.csv`. The original and reused magnetic-fin amplitudes were bitwise equal across all 42 channels including VH. The two different material solves differed by up to 0.04301 m, so this is a genuine change to the solution. A third run also changed the nose to the magnetic material. That caused an actual cache miss, with a maximum amplitude change of 0.04313 m versus magnetic fins alone. Additional key-only checks changed one item at a time in the frequency, look, meridian point, segment density, units and version. Each generated a different key. These are cache integrity tests with no independent absolute reference for the rocket.

For production, start with exact matching in a bounded process-local cache. If stored beyond one process, include the actual solver build, numeric backend and runtime switches in the key and publish only complete, validated records. Prevent two workers from filling the same key concurrently, distinguish cancellation from successful completion, and do not invalidate on unrelated file renames. A one-entry cache demonstrates correctness on this one-frequency sweep but thrashes when cycling through several frequencies. Retain enough individual frequency records to cover a repeated batch within the memory budget, or schedule related variants together by frequency only when the PO path is unaffected. The field test does not establish cache hit rates for changed shapes. Even an unchanged nominal body may yield different extracted meridians if its triangulation or attachment geometry changes.

### Repeated timing

After seeding with the dielectric-fin run, I repeated the magnetic-fin variant in order miss, hit, hit, miss, hit, miss. The median over three solves per condition fell from 40.119 to 16.835 s wall time (2.38×) and from 18.257 to 7.264 s process CPU (2.51×). The maximum complex-channel difference across the six runs was zero. Machine load varied substantially. Misses took 33.3–62.9 s, hits 11.0–19.1 s. `cache_repeat.csv` holds individual times. In the separate first test `cache.py`, fresh magnetic fins took 15.65 s and the same solve with a cache hit took 7.49 s. Including 10.68 s to solve the dielectric-fin variant and populate the entry yields a two-variant speedup of 1.45×. This measured speedup is specific to the example, call size and successful cache match. Reusing the rounded-body field leaves the complete-mesh solve and subtraction cost in place. Any change to the actual rounded-body call has to be costed as a new solve.
