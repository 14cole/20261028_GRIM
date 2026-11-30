# Probe-free closed-coating controls

**Use the shipping regional combined-field formulation when an artificial resonance is a concern.** A separately implemented weak combined-field boundary-element prototype reproduced the good behavior on both precisely tuned interior modes in this study without auxiliary points in the air, core or coating. A point-collocated implementation of the same trial potential was much less accurate at the same number of unknowns. This is a formulation and field-accuracy experiment. It does not establish the cost or reliability of another production backend.

## Formulation and checks

For exp(+iωt), take G = −i H₀⁽²⁾(kr)/4. Use three independent, continuous quadratic densities on the supplied straight panels. The exterior scattered field is represented on the outer contour by Dφ + i k₀ Sφ. In the coating each contour contributes Dφ − i k₁ Sφ with its outward coating normal, which reverses on the inner contour. These imaginary couplings regularize the auxiliary interior trace problem. Physical field and material-weighted normal derivative are matched at the outer interface. At the PEC core impose the Dirichlet condition for TM and the Neumann condition for TE. For the source wave exp(+i k₀ x·d), compute monostatic amplitude from the exterior representation. Both polarizations solve 180 directions 0°, 2°, …, 358°.

The new implementation integrates weakly singular source kernels on each panel, using a split fourth-power coordinate map at near and same-panel targets. Maue's identity replaces the hypersingular normal derivative of the double layer. In the weak implementation it gives a normal-weighted k² single-layer term and a negative single-layer pairing of the source and test tangential derivatives. Interface jumps use the quadratic mass matrix. Curved smooth outlines are represented here by their literal polygon facets. No probe residual is included in forming or solving the system.

An ablation keeps the same trial densities, layer kernels, jumps and far-field integral but collocates the three field equations at two points inside each panel. The strong Maue derivative uses an analytic same-panel endpoint contribution. Independent off-surface finite differences for an exactly representable boundary trace converged toward that derivative; a two-offset extrapolation differed by 1.24e−5 relative to its maximum. Nevertheless, the resulting coarse angular fields were poor. At the exact vacuum core mode and 192 unknowns, point collocation gave 20.42% TE and 7.89% TM peak-normalized field error. The weak formulation at 192 unknowns gave 0.0691% and 0.0441%. Both had near-machine-precision algebraic residuals. Weak testing changes how the discretization resolves the boundary equations.

## Resonance measurements

The core is a 50 mm square centered at (−4,2) mm, surrounded by a 103 × 88 mm rectangular contour centered at (3,−1) mm. The alternative core is a regular polygon inscribed in a circle of radius 25 mm at the same core center. The core mode is c√2/(2a√εr), using μr=1 and a=50 mm. The outer-contour mode is c√(1/w²+1/h²)/2 in air. Tested frequencies were the exact value and 0.98/1.02 times that value. The vacuum square reference is a separately meshed bare PEC square with the outer interface removed. For the lossless coated square the reference is the previously independently augmented direct-trace solution. For the transparent circle we use the exact translated bare-circle series. Its faceting error remains part of the measured discrepancy. For the lossy coating the comparison is to an independently assembled finer shipping Galerkin solve; it is a cross-implementation check.

| Exact mode | Weak prototype, 16 subdivisions, TE / TM | Weak fine spot, TE / TM | Shipping P2, 48 subdivisions, TE / TM |
|---|---:|---:|---:|
| Vacuum square core, 4.239706 GHz | 0.01229% / 0.00822% | 0.00342% / 0.00201% | 0.04279% / 0.03672% |
| Lossless εr=2.25 square core, 2.826470 GHz | 0.03279% / 0.02529% | 0.02729% / 0.03167% | 0.02843% / 0.02889% |
| Transparent outer rectangle, circular PEC core, 2.240394 GHz | 0.09129% / 0.09252% | 0.02248% / 0.02297% | 0.09697% / 0.09999% |
| Outer rectangle and εr=2.25−0.0225i shell, 2.240394 GHz | 0.01835% / 0.01946% | 0.01799% / 0.02185% | 0.01201% / 0.01544% |

At the offset frequencies the largest 16-subdivision weak error over all channels and fixtures was 0.09871% of channel peak. Its largest 1-norm condition estimate across the full exact-and-offset series was 7582. For each fixture and polarization, the exact-mode condition estimate divided by the larger of its two neighbor estimates was at most 1.000. At 16 subdivisions, the pointwise prototype still had 3.55–11.23% exact-mode errors on the same fixtures. Reported percentages are max angular complex discrepancy divided by the reference peak independently for each polarization.

The 96-facet circle used a single quadratic panel per original core edge in the first two weak levels. The fine circle spot also doubled the number of literal core facets to 192, so its improvement includes a shape change. The other spot cases keep the identical physical polygon. Independent references of the prior study have finite discretization error for the square. In particular the augmented lossless-core reference differed from the prior highly refined GHOST field by about 0.03%. We cannot resolve an absolute continuum error smaller than that uncertainty from this comparison.

The shipping benchmark retained **both** the inner and outer interfaces on the vacuum runs. We counted nonzero complex S/D coefficients by observing the values returned by the unmodified regional coupling routine at runtime. All jobs had three active interface/region couplings, both polarizations passed the discrete quality test, and all complete complex angle arrays are archived. This uses the existing regional combined S/D representation on closed boundaries. The new implementation is another weak Galerkin discretization of an indirect combined field; it does not rescue Codex's previous direct-trace Nyström collocation by a parameter change.

Each benchmark call was run in a fresh, low-priority single-thread Linux process. The times in the JSON files start after Python imports and cover setup, matrix work, both angular solves and writing the complex array. Whole-process peak RSS includes imports. The research and production paths do different amounts of geometry qualification. The low-priority processes shared a host with other jobs, and were allowed to use different single CPU cores as the main tests finished. The clocks do not support comparisons of runtime. These small-system tests on one host do not establish a proof of resonance freedom at every frequency or at open, touching, partially coated or multi-junction configurations. We did not test Windows or a 32 GB desktop.

## Reproduction

Use baseline GHOST commit 0ebf02758a37f65237cc5fbadea7dda5f31b1892. Source, exact .geo descriptions, per-element subdivision abscissae, all 180 complex fields per channel and per-process records accompany the study. The smooth reference arrays and independently computed square references are provided in reference/. Their source paths and array names in the preceding coated-nystrom audit at 2508753 are recorded in reference/index.json. The .geo records from the independent prototype describe physical geometry; its numerical partition is recorded inside each corresponding NPZ. The shipping .geo records include the public subdivision properties.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
CPU=0 bash run.sh
CPU=0 bash weak.sh
CPU=1 bash spot.sh
CPU=1 bash shipping.sh /path/to/GRIM
CPU=1 bash shipping_fine.sh /path/to/GRIM
python verify_operators.py
python collect.py > reproduced_comparisons.json
```

Start in a new evidence copy for a fresh run. The preceding audit's reference arrays can also be re-extracted by running references.py with its unpacked directory. The two formulations use the same complex phase convention without fitting a scalar or rotating fields.
