# Geometry translation and angular solve cost

A small change to plane-wave evaluation recovers angular compression in the shipping Compressed backend when a relatively small target is placed far from the coordinate origin. GHOST already factors the block of incident waves with pivoted QR, solves for the retained basis and checks the reconstructed solutions against the physical right-hand sides. This experiment keeps those checks, the existing tolerances, both polarizations, and every requested observation angle.

## Fixed-mesh measurements

All jobs used the normal `solve_monostatic_rcs_2d` entry point with strict quality checks. The wavelength was 0.2 m (1.499 GHz). The mixed fixture is an asymmetric conductor and a separate lossy dielectric. The other fixture is one asymmetric, lobed conductor. The literal fixture files (regenerated for earlier runs using the unchanged procedural fixture), full complex fields and measurements are in `runs/`. Here “full” covers [0°, 360°) and “half” covers [0°, 180°), without duplicating an endpoint. Counts are total solved columns, TE/TM, over both angular batches where applicable.

| Fixture | Angles, geometry displacement | Stock columns | Local-phase columns | Max same-coordinate field discrepancy |
|---|---|---:|---:|---:|
| Mixed, 1,800 unknowns, P1 | 180 full, 2 m | 180/180 | 51/53 | 8.3e-15 |
| Mixed, 1,800 unknowns, P1 | 180 half, 20 m | 180/180 | 38/44 | 8.6e-14 |
| Mixed, 1,800 unknowns, P1 | 360 full, 20 m | 360/360 | 61/72 | 9.7e-14 |
| PEC, 1,620 unknowns, P1 | 180 full, 2 m | 72/79 | 43/41 | 1.4e-14 |
| PEC, 1,620 unknowns, P3 | 180 half, 2 m | 83/81 | 34/32 | 1.6e-14 |
| PEC, 1,620 unknowns, P1 | 16 half, 2 m | 16/16 | 16/16 | 8.4e-15 |

Each error is the worst angle of the complex-amplitude difference divided by the maximum reference amplitude of that polarization. Every job in the table passed GHOST's quality gate. After multiplying the origin-centered stock field by the exact two-way translation phase, discrepancies on the mixed and PEC comparisons were at most 6.7e-13. These are solver consistency checks using the same mesh, not independent discretization-accuracy measurements.

On the 360-angle, 20 m case, three fresh-process pairs ran in the order AB, BA, AB, with one thread and a pinned core on shared Linux. Complete-job wall time includes imports, input generation, geometry reading, mesh, coefficients, both solves, quality checks and writing all angle fields. The timer starts just after Python interpreter startup. RSS is the peak process resident set size.

| Metric | Stock median [min, max] | Local phase median [min, max] |
|---|---:|---:|
| Complete job, s | 15.07 [14.21, 15.10] | 14.27 [13.92, 14.37] |
| Angular solve/check stage, s | 1.760 [1.698, 1.844] | 1.288 [1.224, 1.389] |
| Compressed assembly, s | 10.79 [9.87, 10.92] | 10.35 [10.28, 10.42] |
| Process CPU, s | 14.81 [14.11, 14.95] | 14.19 [13.31, 14.22] |
| Peak RSS, MiB | 204.86 [204.75, 204.87] | 196.29 [196.24, 196.39] |

The angular stage took 27% less time. Complete-job medians differed by 5.3%, with overlapping ranges and measurable variation in matrix assembly, which the patch does not change. The two 180-full PEC pairs took 11.94 and 11.61 s on stock and 11.50 and 11.66 s on the candidate. The corresponding angular times were 0.66 and 0.76 vs 0.50 and 0.51 s. At 16 angles wall times were 10.96 and 11.04 s. Faster angular algebra generally accounts for only a fraction of complete-job time.

## Why the translation changes cost

Translation multiplies every incident-wave column by a common unit phase. Exact matrix singular values are invariant. With binary64 arithmetic, separately evaluating a large absolute-coordinate phase at every panel introduces small, independent phase errors, which exceed the basis discovery tolerance. On the first mixed TE batch of 180 angles, the shipping QR at its 2e-15 relative tolerance needs 51 columns at the origin and 95 after a 2 m translation. The latter exceeds the allowed rank and activates the all-angle path. Multiplying the already-generated columns by the inverse common phase leaves those counts unchanged. At 20 m, the first 256-angle TE batch has QR rank 232 on stock and 48 with local phase evaluation.

The research patch subtracts one shared origin from the panel centers before evaluating the oscillatory incident waves, then restores one phase per direction. The same physical loads reach the original QR, solve, per-column residual and exact-row checks. Choosing the first element's first endpoint gives every mask a consistent anchor in these fixtures. Production would need empty-mesh handling and should consider a whole-geometry origin that behaves well on widely separated components. The patch affects batched load formation and does not change storage across runs.

## Electrical size and alternative basis

A proposed Fourier angular basis did worse than the existing QR on the centered mixed fixture. It needed 70/72 columns for 180 angles over the full circle against QR's 51/49, and all 180 on the half circle before falling back to QR's 38/38. Discard the Fourier proposal on this evidence.

As an electrical-size screen, `electrical_size.py` samples incident plane waves at 1,024 outline points on an irregular 20-foot conductor. At 5 and 15 GHz all 180 or 360 columns were required even at a relative Frobenius tolerance of 1e-8 on the half- and full-circle layouts studied. At 2 GHz the 180 half-circle sample needed 164 modes at 2e-15, and 180 full-circle needed all 180. This tests incident traces only. The earlier 32,768-unknown study also found full rank on its electrically large body. An offset changes the numerical phase evaluation, whereas intrinsic angular rank depends on electrical diameter. This experiment supports no general acceleration claim for a 20-foot target.

## Decision and reproduction

Independently replicate the phase-origin change on a translated, electrically modest body with an independently written fixture before considering a production PR. Include a centered control, Dense and Automatic solves, masks, empty selection, several index contrasts and CPU/library combinations, and a strongly asymmetric placement far from any chosen anchor. Price the extra phase multiplication on largely uncompressible bodies, and retain the existing physical-column checks. This study used a single-thread Linux container, two fixed-mesh fixtures and no physical 32 GB desktop or Windows host. It did not change release code.

Run `bash run_experiment.sh /absolute/path/to/main-3087561 /absolute/path/to/new-output` from the extracted archive, using a checkout of main at `3087561` as the first argument. The runner copies the GHOST tools to a temporary directory, applies the experiment patch and measures the 360-angle series and controls. The original smaller exploratory runs used an identical production library tree at `31b5c37`. `summarize.py` recalculates field comparisons and costs. `ranks.py` calculates singular-value and QR ranks from optional RHS captures (regenerated by the runner). Capturing these intermediate matrices adds I/O and was disabled in the three timed run pairs.
