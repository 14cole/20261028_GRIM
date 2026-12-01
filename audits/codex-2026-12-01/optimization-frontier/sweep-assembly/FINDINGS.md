# Reusing work inside one 65-frequency GHOST sweep

The [reproduction archive](sweep-assembly-evidence.zip) contains the original directory, including the literal mixed-material and PEC inputs, drivers, full per-angle complex fields, per-frequency metadata and complete command list. Extract it before running the commands below.

The most effective change on the common fixed-reference mesh was to build that mesh once for each distinct set of inputs. On the lossy pentagon it cut a 65-tone job from 97.44 s to 36.87 s, with bit-identical fields in both polarizations and unchanged peak RSS to within 1 MiB. Interpolating the far operator itself reproduced the fields but moved little wall time and raised peak memory. These are separate experiments on Linux at main 3087561.

## Complete jobs

The asymmetric dielectric pentagon spans 37 mm, with relative permittivity 2.1−0.12i and permeability 1.04−0.02i. Each job returned both complex co-polarized fields at 180 monostatic angles across 65 equally spaced frequencies from 2 to 15 GHz (23,400 fields in total). Runs were in fresh processes, one assembly and one BLAS thread, native Linux libraries and Dense solves. Wall time covers the public API call through its returned result, excluding interpreter startup and writing the evidence files. RSS is the process high-water mark at return. Separate experiments on other cores of this host could affect time.

| Route | Solve time | Peak MiB | Time inside far tile calculation | Mesh observations |
|---|---:|---:|---:|---|
| Specified P1, panels sized for each tone | 21.66 s | 141 | 3.08 s | 30–170 panels, 62 distinct meshes |
| Standard Automatic meshing, Dense requested | 45.34 s | 146 | 8.34 s | 130 panel builds, 109 distinct meshes, all 65 tones certified |
| Specified P1, common 15 GHz reference mesh | 97.44 s | 141 | 7.30 s | Same 170 panels built 65 times |
| Common mesh, 24-anchor far interpolation per medium | 93.86 s | 368 | 6.74 s | Same 170 panels built 65 times |
| Common mesh, native direct assembly, reuse identical panels | 36.87 s | 141 | 7.47 s | Same 170 panels built once |

The fixed P1 runs exercise the discrete solve without mesh certification. The Standard row includes its refinement and certification. Relative to the exact fixed P1 fields, the peak differences across all tones were 6.82e-4 TE / 3.39e-4 TM for tone-sized P1 and 2.76e-4 / 1.04e-4 for Standard. Those are differences between meshes. No independent reference was used to infer absolute field error.

### Far operator interpolation

The prototype replaces the native single-layer and normal-derivative accumulators before Galerkin scatter. It calls the same compiled GHOST kernel using eight-point Gauss on a fixed mesh at 24 log-spaced Chebyshev nodes per medium. It fits each panel-pair contribution after removing its center-to-center phase and leading square-root dependence on wavenumber. The exact near, singular and touching interactions, regional combinations, factors, right-hand sides, residual evaluations and field evaluation still run at each requested frequency. All anchor builds, tables, reconstruction and exact remaining assembly occur inside that one timed solve. No saved solutions or operators from other jobs were used.

There were 48 exact anchor tile calls and 130 reconstructed tiles, across air and a constant lossy dielectric. Building and storing the anchors took 4.05 s; evaluating them took 2.60 s. The 203 MiB of resident coefficient data helped raise process peak from 141 to 368 MiB. The maximum over all tones of max-angle complex difference divided by the corresponding exact field's peak was 4.57e-13 TE and 2.88e-13 TM. The native far calls on the exact common mesh took just 7.30 s in total. The 3.6-second wall difference between single complete runs is unsuitable for a performance claim. This is an accuracy demonstration on a small constant-material fixture.

The ordinary tracking mesh also defeats this particular reuse mechanism. Counting unordered physical panel pairs by bit-identical oriented endpoints and the shipping far threshold of three times the longer panel, the most frequent pair recurred at only six of 65 tones. None can repay eight exact anchors. Across both mesh builds per tone in Automatic, no such pair occurred at least 16 times, even counting repeats within a single tone as reusable. All 13,872 far pairs on the common mesh appeared 65 times. The test does not count distinct panels related by translation, rotation or scale. A narrower-band sweep or fully specified panel counts can have a different overlap distribution.

### Repeated panel construction

On the common mesh, the timed panel builds alone took 61.40 s on the interpolation run. Avoiding 64 duplicate builds with native exact assembly reduced that stage to 1.02 s. The per-tone system and both polarizations were still built, factored and solved. The native far kernel actually took slightly longer in this faster run.

Profiling one standard panel build on the pentagon found 650 calls to the corner singular-exponent solver, or five corners by two polarizations by 65 sizing frequencies. There were 32,500 transfer-matrix calculations even though both media have constant properties. The exponent depends on the ordered angles, local material coefficients, wall status and polarization. Repeated identical tuples are amenable to exact reuse without changing the root finder.

A pure mathematical alternative retained up to 2,048 exact corner inputs for the duration of one API call. With panel construction left intact, 42,240 hits and 10 misses reduced the pentagon's fixed-reference run to 41.53 s / 141 MiB. Panel construction totaled 0.38 s, and both returned fields were bit-identical to stock. On Standard Automatic the same experiment produced 1,134 hits and 166 misses but took 45.59 s versus 45.34 s stock, with all tones again certified and bit-identical. Many cache hits need not move end-to-end time when most of the job lies elsewhere. This prototype uses the full precision of each tuple; it does not quantize frequency, angle or material parameters.

The multitone public Python functions in twod/solver.py accept mesh_reference_ghz. The shipped local/HPC worker in runs/worker_pipeline.py submits a single frequency and has no shared-reference argument. A tracked-source search found no GUI control passing this argument. A 62% improvement therefore applies to this fixed-reference API example. The 21.66 s tracking solve already avoids much of the overmeshing and was faster than either common-mesh path.

## Independent calibration controls

These runs specify a 15 GHz common reference and use the public Standard certification controller with a global P1 base/fine pair. Each contains 17 descending frequencies, both polarizations and 180 angles. The candidate ran before the stock control on each fixture, reversing the pentagon run order. The test keyed reuse by full geometry snapshot (including refinement), material object, scale, wavelengths, full frequency set, panel limit and grading/density flags. It replayed panel-builder messages on each hit. Only the base and refined lists were retained.

| Fixture | Native exact | Reuse two panel lists | Panel stage | Peak MiB, exact / reuse |
|---|---:|---:|---:|---:|
| Seven-edge notched PEC | 9.98 s | 10.91 s | 0.118 → 0.008 s | 107.9 / 108.3 |
| Lossy three-sided dielectric, magnetic permeability | 22.20 s | 16.83 s | 4.84 → 0.25 s | 118.2 / 118.3 |

On both controls, 34 builds fell to 2. Every returned sample column, including complex fields and per-angle residuals, matched bit for bit. All 17 certifications, condition estimates, mesh-convergence and quality-gate records, warnings and informational messages matched. Full metadata is archived. The differences are recorded time and memory telemetry. PEC's cheap panel stage makes a whole-job gain implausible on this fixture. The dielectric shows a second positive complete-job example. Timings are one fresh run per method and fixture. Generalization to strongly dispersive materials, arbitrary GUI jobs, Windows or a physical 32 GB desktop is untested.

## Reproduction

Set SOURCE to an export of main 3087561 containing tools/GHOST. Use one CPU thread for each library. All output files are created locally. To score different-mesh field differences, the score script uses the direct fixed P1 solve as the baseline. The subdirectory contains two independently defined fixtures and every metadata/column comparison.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python sweep_assembly.py "$SOURCE" tracking tracking
python sweep_assembly.py "$SOURCE" fixed fixed
python sweep_assembly.py "$SOURCE" automatic automatic
python sweep_assembly.py "$SOURCE" fixed candidate --model
python sweep_assembly.py "$SOURCE" fixed memo --reuse-panels
python sweep_assembly.py "$SOURCE" automatic automatic_exp --reuse-exponents
python sweep_assembly.py "$SOURCE" fixed fixed_exp --reuse-exponents
python score_sweep.py
python profile_first.py "$SOURCE"
cd control
python certified_control.py "$SOURCE" reuse --reuse
python certified_control.py "$SOURCE" exact
python compare.py
python certified_control.py "$SOURCE" dielectric_reuse --reuse --fixture lossy_wedge.geo
python certified_control.py "$SOURCE" dielectric_exact --fixture lossy_wedge.geo
python compare.py dielectric_
```
