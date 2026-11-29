# GHOST backend architecture experiments

**The strongest single-frequency lead is to change how GHOST builds the boundary matrix.** A panel-based Nyström prototype on the user's literal straight edges achieved the same field-error budgets as GHOST's current Galerkin backend with shorter numerical times on two asymmetric conducting geometries. This is a reason to develop one more prototype. The evidence does not currently justify a production backend change for the mixed PEC/dielectric airfoil.

Baseline main is 0ebf02758a37f65237cc5fbadea7dda5f31b1892. The experiments concern numerical internals. Their inputs are fixed geometries and their outputs are complex fields at the specified physical angles. All reuse is within a single job. None requires storing old user solves. The timings were collected on Linux x86-64 on one host with a 16 GiB container limit. They do not estimate runtime or peak RAM on a full-size, 32 GB desktop workload.

## Change the discretization before choosing Dense or Compressed

GHOST integrates each source panel's contribution and tests it over an observing panel. Nyström collocation enforces the boundary equation at selected points. For well-separated panels a matrix entry can be evaluated from a weighted kernel at those points. Neighboring panels, corners and singular terms receive dedicated integration. This changes the cost of creating an entry. Dense storage and LU in the prototype still scale as the square and cube of the unknown count. How to apply GHOST's compressed factorization to the resulting operator remains untested.

We solved all 360 monostatic directions at 4 GHz on the same two closed, asymmetric PEC contours. Tests used TM polarization; the 24-edge irregular polygon spans 152 × 93 mm, and the nine-edge concave polygon spans 130 × 87 mm with a 10 mm open slot. Their widths are about 2.0 and 1.7 free-space wavelengths. A 20-foot span at 15 GHz is roughly 305 wavelengths, well beyond the measured PEC cases. Measurements include numerical assembly, factorization, condition estimation, batched solves, projection and residual checks. The prototype implements one physical formulation and emits complex amplitudes. GHOST's general path also builds production diagnostics. See alternative/README.md for file-to-field timings, which have a larger difference in scope. In the native comparisons the production process mapped the shipped Linux far and table libraries, as well as the near library on the slot.

Four fresh processes per route at the initial thresholds gave the following medians. Field error is the largest absolute complex-amplitude difference across angles divided by the reference peak at that frequency and polarization. This metric retains phase and remains finite at nulls. It does not measure the relative depth of each individual null.

| Same output-error budget for both routes | GHOST numerical time | Nyström numerical time | Attained error, GHOST / Nyström |
|---|---:|---:|---:|
| 24-edge polygon, 0.05% | 160 ms | 40 ms | 0.0244% / 0.0312% |
| Slotted polygon, 0.1% | 202 ms | 101 ms | 0.0688% / 0.0908% |

A second experiment tightened the budgets, obtained finer references from both discretizations, and searched intermediate GHOST panel counts and Nyström polynomial orders. Three fresh processes per selected configuration gave the medians below. Both configurations had to pass against every reference used for selection. The ratios apply to these selected meshes and measured numerical stages. A finite set of mesh comparisons cannot give a rigorous error bound to the continuum solution.

| Geometry | Error budget | GHOST / Nyström worst field error | GHOST / Nyström numerical time | Time ratio |
|---|---:|---:|---:|---:|
| Irregular polygon | 0.01% | 0.00988% / 0.00956% | 222 / 49 ms | 4.52× |
| Irregular polygon | 0.001% | 0.000941% / 0.000932% | 451 / 149 ms | 3.03× |
| Slotted polygon | 0.01% | 0.00962% / 0.00548% | 666 / 490 ms | 1.36× |
| Slotted polygon | 0.001% | 0.000915% / 0.000841% | 3.187 / 0.869 s | 3.67× |

Picking from coarse doubling sequences distorted the comparison in both directions. The original tested settings suggested a Nyström loss on the irregular polygon at 0.001%; an intermediate polynomial order met the same target three times faster than the competitively meshed GHOST run. On the slot at 0.01%, an intermediate GHOST mesh reduced the apparent benefit from 2.56× to 1.36×. These experiments choose meshes retrospectively using the finer reference fields. A production implementation must discover a suitable resolution on its own and charge for the search. Both methods here used dense matrices; peak process RAM on small test cases includes solver-specific library and interpreter overhead.

Accuracy controls include an exact cylinder series, analytic outgoing fields from displaced sources, an independent phase-translation test, and successive GHOST and Nyström refinements. A 36-point coarse solve on the slot returned a 3.9e−16 relative algebraic residual despite a **33.1% field error**. Refinement at the corners recovered the field. A 972-node slot run agreed with an independently refined 2,349-panel GHOST run within 1.59e−7 of peak; the last refinement of each method changed its field by more than their difference. Substituting a smooth curve through the 24 supplied vertices would have changed the complex field by 5.75% at this frequency. Preserving each submitted edge and testing the discretization independently are essential.

## Does cheaper boundary sampling already solve the dielectric problem?

I tested a distinct full-wave approach for transmission, the method of fundamental solutions. It places fictitious sources to either side of the interface and matches the field and its material-scaled normal derivative on the boundary. It avoids singular Galerkin quadrature and supports both scalar polarizations in these experiments. This is a separate hypothesis from panel Nyström on PEC.

On a translated, homogeneous dielectric circle the source solutions agreed with an independent cylindrical series to 1.3e−13 of peak or better at 4 and 12 GHz for both polarizations over 180 monostatic directions. The literal 12-sided asymmetric dielectric exposed the weakness. One tested 144-source-per-region placement gave far-field errors of 0.712% for TE and 0.0693% for TM, with much larger discrepancies in the flux continuity condition at independent boundary points.

Even on a finely faceted 256-edge asymmetric dielectric, changing source count and offset produced nearly identical estimates that were still about 0.0725% and 0.00794% away from the refined GHOST fields for TE and TM. The maximum flux jumps on the literal edges, after scaling by the free-space wavenumber, remained at 5.0% and 1.1% of unit incident-wave amplitude. Two GHOST refinements changed the two fields by just 0.000191% and 0.0000663%. Agreement between repeated source approximations or an exact smooth cylinder alone would have given a misleading impression of accuracy on a submitted polygon. This rules out adopting the tested fictitious-source method and motivates a true interface quadrature prototype.

## Can the many monostatic angles be made cheaper?

A Fourier basis for incident fields reduced linear solves on an asymmetric dielectric. On a 10 GHz case with 1,152 unknowns per polarization and 360 directions, Fourier solved 91 angular modes and production's existing pivoted QR solved 94. Their load, solve and verification stages took 0.672 and 0.661 s respectively, versus 0.955 s with the current automatic policy on this fixture. On the 181-direction sector, QR needed 56 solves and took 0.379 s; the full-circle Fourier basis still needed 91 and took 0.430 s. Each measurement covers both polarizations. Counts alone omit reconstruction and the true residual checks on every physical right-hand side.

At 15 GHz on a four-times wider contour with 1,536 unknowns per polarization, the Fourier approach required 313 modes even for 181 requested incidences. That stage took 1.10 s versus 0.412 s with the current automatic policy. The full-circle stage was also slower. A deliberately underresolved nine-mode case rejected and recomputed 351 of 360 directions per polarization; the final field agreed with direct to 3.03e−15 of peak. There is no case here for a separate default Fourier path. If the load/solve stage dominates a representative desktop profile, an internal selection experiment for the existing QR path is more defensible.

An exact adjoint offers a different saving only where many illuminations share very few receivers. With 180 illuminations and two fixed receivers it reproduced 720 public complex amplitudes within 5.97e−15 of peak on the 1,152-unknown fixture, with 3.1–3.3 ms of post-factorization work per polarization versus 51–62 ms. In a monostatic sweep each incident angle has its own receiver. The two-receiver comparison supplies no saving for that diagonal.

## Can neighboring frequencies share more work?

| Change tested on fixed meshes, both polarizations | Result | Decision for a 32 GB, 180–360-angle workload |
|---|---|---|
| Interpolate the physical matrix between exact frequencies | A 17-tone, 2–2.25 GHz job went from 5.45 s to 3.65 s, with true matrices assembled independently outside timing. All 16 held-out frequency/polarization groups subsequently passed on every angle. At 2–2.5 GHz only 6/16 passed without correction. On 2–4 GHz with the higher-index dielectric, nine anchors gave a worst field error of 37.4% of peak and no groups passed even after three corrections. | No whole-matrix bank. Nine double-complex operators for each of two polarizations would consume 35.07 GiB at 11,434 unknowns, before LU or fields. A low-storage blockwise construction would need an independent error check that preserves the time saved. |
| Reuse one previous LU with guarded correction | At 1,152 unknowns and 181 angles even a 4 kHz move from 4 GHz needed two corrections. The five-frequency job took 14.27 s versus 11.23 s with fresh LU; peak was 186 versus 148 MiB. Larger steps triggered fallback. | Keep fresh factorization for this use. This comparison used matching experimental equation checks and a separate production reference. |
| Learn a reduced current basis on training frequencies | Five exact frequencies trained 96 current modes for a 512-unknown problem. All 720 held-out columns passed on a narrow band. Three anchors on the same band passed zero at that rank. Even 384 modes failed on the wide 2–12 GHz control. Dense assembly was still required at the target frequencies. | No measured whole-job speed or peak-RAM gain. Training and independent condition/accuracy checks must be charged to the job. |

## What to investigate next

1. Make a dielectric transmission formulation using the same panel-local integration and test both polarizations on the same literal edges. Include an exact dielectric cylinder, an asymmetric dielectric with corners, a thin coating against a conductor and a near-contact or slot. Check interface continuity away from collocation nodes, complex fields against an independent reference, and mesh refinement. In particular the shipped airfoil contains TYPE 2, 3, 4 and 5 segments.
2. Only if the dual-polarization physical tests pass, compare fresh-process geometry-to-final-field time and peak RAM with both shipping Dense and Compressed on the same requested outputs and accuracy. Sweep electrical size, include 180 and 360 directions, use the bundled kernels, and charge all admission, condition, field and output work. Record the quadrature, factorization and projection stages separately so a gain in assembly can be distinguished from a dense LU bottleneck.
3. Leave unrelated production changes out of this investigation. The delivery criterion is a repeatable benefit on one representative mixed-material geometry under the target desktop memory budget at the required complex-field accuracy. If that fails, the scalar PEC experiment remains useful as a scoped result.

REPRODUCE.md indexes the per-study reports, scripts, native-library information and compressed raw fields. This branch contains research and evidence only.
