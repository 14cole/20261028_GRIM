# Recursive corner compression for literal polygon scattering

**Pursue corner-local elimination for a second-kind boundary integral operator. Require an independent treatment of close surfaces and use a resonance-safe PEC formulation.** This study implemented recursive compressed inverse preconditioning (RCIP) for two scalar PEC equations and a coupled Müller transmission equation. The coarse global systems kept all interactions between corners. Local solves accounted for dyadically finer panels inside each corner.

On a 0.32 m PEC L at 15 GHz (16 wavelengths across), counting two full solves to check convergence, local compression cut 8.95 s / 793 MiB to 1.67 s / 150 MiB against otherwise identical refined Nyström. Both methods reproduced an independently refined GHOST Galerkin solution within 1.3e−5 of channel peak for TE and 4.1e−6 for TM. A lossy dielectric L also benefited from local compression. A 0.4 mm slot and an exact interior resonance each exposed a different failure. No ARC, open sheet, junction of multiple materials, 20-foot model, Windows machine or 32 GB desktop was tested here. All tests used CPU dense global factors.

## Methods and scope

All PEC and dielectric inputs use the submitted straight boundaries in metres. The six-edge L spans 80 mm (1.33 wavelengths at 5 GHz, four at 15 GHz). Scaling it by four gives the 320 mm L. Positive-x/negative-y is the missing quadrant of the reentrant corner. A translation moves the phase origin away from geometric symmetry. Each real-frequency solve computes TE/VV and TM/HH over 180 monostatic angles, 0 through 358 degrees in 2-degree increments. The time convention is exp(+iωt) and the outgoing kernel uses Hankel functions of the second kind.

Each corner owns one coarse Gauss panel on either side, separate from its nearest neighbor's panels. Splitting those two panels in half adds a new layer, with the next bisection working toward the vertex. The global system has q nodes per original panel. Fine-grid exterior fields reconstruct the actual densities at every refined node. No angular interpolation or reflection symmetry is used. In PEC, TM uses an exterior double-layer Dirichlet equation, and TE an exterior normal derivative of a single layer. The matrices are separate and each factor serves all directions.

At each corner, the fine local inverse is compressed to its action on q-point polynomials on the two surrounding panels. If P interpolates the coarse density and W holds Gauss weights, the weighted restriction is Q = Wc⁻¹ Pᵀ Wf. The next level absorbs the previous response into the inner subblock. Thus the largest local factor is 4q per scalar equation at every depth. The global second-kind equation uses the compressed response on the right of the smooth remainder, retaining all regular inter-corner interactions. Evaluating the fine far field costs additional storage and time per angle. This prototype stores local reconstruction maps to make that cost explicit. Dense global work still scales cubically in the coarse count and dense storage quadratically. A production H-matrix or FMM adapter has yet to be tested.

For the lossy dielectric, εr = 3.1−0.17i and μr = 1.2−0.055i, so interior and exterior wavenumbers differ. Two unknowns at each node represent the physical trace u and exterior normal derivative divided by k0. Continuity of u and the material-weighted normal derivative yields a direct Müller system. With α = μr for TM or εr for TE, its four blocks are I + D1 − D0, k0(S0 − αS1), 2(N1 − N0)/[(1+α)k0], and I + 2(K′0 − αK′1)/(1+α). Here S is the single-layer operator, D its double-layer counterpart, K′ the normal derivative of S, and N the normal derivative of D. The strong singularities cancel in N1−N0. The code expands the difference analytically at small kr to avoid catastrophic cancellation and uses a closest-point split with fourth-power mapping on near panels. Both traces participate in the same corner response and the largest local solve is 8q. Every global cross block is retained. This implements one closed homogeneous dielectric in air. An air-equivalent interior produced a maximum absolute scattered amplitude of 2.31e−16 for both polarizations.

The recursive construction follows Helsing. Helsing and Karlsson studied accurate combined-field acoustic scattering on cornered cylinders. Their resonance-safe formulations are a basis for extending this test. The development PEC equations used here are deliberately simpler. [RCIP tutorial](https://doi.org/10.1155/2013/938167) · [Cylinder scattering with corners](https://doi.org/10.1109/TAP.2013.2258317)

## Accuracy and cost

Every reported discrepancy is the largest absolute complex field difference over the 180 views, divided by the peak of that reference polarization. The raw arrays retain phase. For example, the 5 GHz PEC q8/12-level trial differs from identical-fine-grid summed Nyström by 7.44e−9 TE / 3.67e−9 TM, and from fine Galerkin by 6.22e−6 / 9.55e−6. Its greatest pointwise relative differences from Galerkin at angles stronger than 1% of peak are 1.44e−4 / 6.69e−5. The 16-wavelength L reaches about 0.2% of peak at its weakest TE view. The summary reports the weakest angle, error at that angle, RMS and above-1%-of-peak pointwise relative error for every reference. A peak-normalized comparison cannot establish a fixed percentage of the field at every angle.

| Case and detail | Global unknowns per polarization, full → RCIP | Fresh process seconds, full → RCIP | Process peak MiB, full → RCIP | RCIP discrepancy vs independently refined GHOST TE / TM |
|---|---:|---:|---:|---:|
| PEC L, 5 GHz, q8, depth 12, median of three alternating fresh runs | 1,344 → 192 | 2.30 → 0.65 | 227 → 83 | 6.22e−6 / 9.55e−6 |
| PEC L, 5 GHz, both depths 12 and 18 charged, median of three fresh jobs | 1,344 then 1,920 → 192 twice | 6.36 → 0.95 | 376 → 92 | 2.98e−6 / 1.41e−6 |
| PEC L, 320 mm, 15 GHz, both depths 10 and 16 charged | 2,160 then 2,880 → 960 twice | 8.95 → 1.67 | 793 → 150 | 1.22e−5 / 4.02e−6 |
| Dielectric L, 5 GHz, q8, depth 9 | 2,112 → 384 | 5.40 → 1.63 | 366 → 94 | 4.10e−5 / 1.20e−5 |

All timings include fresh Python startup, geometry read, both factors, both polarizations at all angles, reconstruction and NPZ output. The driver also writes the literal fixture before reading it. GHOST runs include its own setup, numerical quality checks and GRIM export. Comparisons between full Nyström and RCIP use the same code path, grid, output and acceptance rule. The two-resolution prototype checks each polarization's maximum peak-normalized fine/coarse change against 1e−4. This is a research indicator. GHOST has additional quality controls. Only archived independent comparisons determine actual agreement. For timing variability, smaller-L paired jobs ranged from 4.50 to 6.62 s for full and 0.72 to 1.05 s for RCIP; the host was shared with other research. For the 16-wavelength case there is one paired timing per method.

On the 16-wavelength fixture shipping Standard returned Dense/P3 using 963 unknowns, in 6.39 s / 153 MiB. Its errors versus fine Galerkin were 6.31e−5 / 4.90e−6. On the dielectric fixture Standard completed in 2.36 s / 105 MiB, with errors 3.7e−5 / 6.1e−5. The clearest RAM saving is against a fully refined global Nyström matrix. On these two shipping comparisons the RAM differences are much smaller. The finest RCIP and GHOST P3 fields on the dielectric differ by 3.2e−6 / 1.8e−6. At q8 depth 9 the RCIP versus full dielectric difference is 4.34e−5 / 1.28e−5. Increasing depth to 13 at fixed coarse q8 barely changes the result; increasing global q and panel count reduces the cross-code discrepancy. The lower-order corner compression approximation matters as well as the layer count.

## The narrow gap and its repair

Two offset PEC rectangles have a 0.4 mm gap and 30 mm overlap, approximately half a free-space wavelength at 5 GHz. Shipping Standard refused after its field-change gate. Specified P3 GHOST refinements with 1,878 and a still finer system differed by 2.58e−6 TE / 1.7e−7 TM. A dense Nyström control with accurate close quadrature and 2,000 coarse unknowns differed from the finest GHOST by 4.32e−6 / 5.96e−7. These provide independently discretized comparators.

| Gap treatment | Coarse unknowns | Worst errors vs finest GHOST, TE / TM |
|---|---:|---:|
| Corners only, q8, 12 layers | 192 | 28.8% / 1.87% |
| Corner depth check (18 then 24), both pass a 1e−4 change limit | 192 twice | 28.8% / 1.87% |
| Same grid, 24-point split product quadrature between nearby bodies | 192 | 3.11% / 0.00865% |
| Same special quadrature and 24 layers | 192 | 3.11% / 0.00160% |
| Subdivide only the two facing coarse edges to about 1.2 mm, original quadrature, 12 layers | 624 | 3.10e−5 / 7.22e−5 |
| Same targeted spacing with special quadrature, 12 layers | 624 | 3.12e−5 / 7.22e−5 |
| Same targeted spacing with special quadrature, 18 layers | 624 | 9.29e−6 / 7.86e−6 |

The false acceptance measured 4.00e−6 TE and 2.51e−5 TM change. The coarse edge length along the faces was 11–13 mm. Correcting 456 integral target/panel pairs made a substantial difference, yet underresolved tangential unknowns along the slot could not describe its field. Moving to 624 unknowns cost 1.42 s / 120 MiB at 18 layers. Uniformly raising the global resolution to 1,296 unknowns at 12 levels took 2.72 s / 218 MiB with the same special quadrature. Directly transferring the input-count change to shipping P3 produced 282 unknowns and still missed by 0.257% / 0.0268%. Mesh choices depend on the representation. The two-face rule was developed after seeing the failure. It assumes parallel, facing, overlapping exterior edges of distinct rectangles, with no occluder. Oblique, partially obstructed gaps, dielectric layers, and multiple nearby corners need independent tests.

## Exact resonance

For a 40 mm square the (1,1) cavity frequency is c√2/(2·0.04), 5.299632000 GHz. The ordinary PEC layer equations are nonunique there. At this exact frequency the 18-level prototype differed from refined GHOST by 54.1% TE / 79.6% TM; two GHOST refinements differed by less than 3.7e−6 / 1.4e−6. Estimated compressed 1-norm condition numbers were 1.83e13 / 3.59e7, and relative right-hand-side residuals were 4.74e−4 / 6.60e−10. For TM, changing depth from 9 to 18 changed the field by only 8.13e−6 of peak. At a 1% frequency offset, errors dropped to about 7e−6 / 4e−6 and both conditions were below 300. At a 0.01% offset the TM error remained 6.38e−4. Local inverse compression addresses corner resolution. Unique, well-conditioned physics and an independent acceptance test are separate requirements.

## Decision and next experiment

1. Retain shipping Galerkin and both linear backends. The prototype identifies a promising global-size reduction in localized corner zones; fully charged physical desktop performance on production workloads remains open.
2. Combine the measured corner-local reduction with a resonance-safe PEC exterior formulation, including Neumann regularization, before speed comparisons across a frequency band. A square at its exact eigenvalues is the first check.
3. For multiple close surfaces, classify nonincident material-aware face pairs before solving, then refine or jointly compress both sides of the interaction. Compare against independent face-resolved Galerkin and full adaptive Nyström, including both field and flux at held-out locations. This experiment shows which degrees of freedom mattered on one gap. It supplies no all-geometries spacing threshold.
4. Next stress a coated PEC core, unequal-TYPE material junction and thin layer, where the present two-trace one-region prototype cannot be used directly. A local cluster would include all touching or closely spaced traces and their transmission weights, while preserving the original global material incidence and branch semantics. Bound the condition of each local inverse and the error of the off-patch transfer. Then test the resulting nonlocal operator with production Compressed and 180/360 actual RHS. No H-matrix time/RAM inference is justified from this dense study.

## Reproduction and data

Use Linux, Python with NumPy and SciPy, and the pinned GHOST dependencies for the shipping controls. `checkout` is a clean repository export at `394f7826bd80e69c71cd0d749424bcf45331c0be`. To start new processes for every case, copy the scripts to a fresh directory without prior results.

```sh
OPENBLAS_NUM_THREADS=1 python run.py /path/to/checkout
OPENBLAS_NUM_THREADS=1 python run_transmission.py /path/to/checkout
OPENBLAS_NUM_THREADS=1 python run_gap.py /path/to/checkout
OPENBLAS_NUM_THREADS=1 python paired.py
python summarize.py
```

Each fresh-process record ends in `.time.json`; `.json` contains process peak and dimensions, `.geo` the literal input, `.npz` all raw complex fields, `.log` execution output and any refusal, and `.grim` the native GHOST export when produced. `summary.json` recomputes each comparison from these arrays. Experiments were adaptive research. The gap fix and resonance stress were added after the first positive polygon runs.
