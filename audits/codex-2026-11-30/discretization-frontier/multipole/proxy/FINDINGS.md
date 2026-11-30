# Direct boundary moments rescue the unstable polygon scattering map

On the original 5 GHz closer polygon pair, the order-19 map recovered from isolated far-field samples gave errors of **24.38 times** the peak TE field and **21.43 times** the peak TM field. Computing the same map from scaled cylindrical incident waves and actual Galerkin boundary densities reduced those discrepancies to **0.0532% TE and 0.0111% TM** on the same coarse local meshes. Scaled global condition numbers fell from approximately 1e31 to 2.00 and 2.80. Errors here use a separate monolithic GHOST P3 assembly refined to 48 panels per original edge, evaluated over the same 180 monostatic angles. This reference has 2,448 unknowns. Its last refinement changes the fields by 0.00382% TE and 0.00132% TM.

The bodies are the asymmetric PEC and dielectric polygons in `../local/near.geo`. Their actual closest clearance is 7.453 mm, about 0.124 free-space wavelength. Bounding-box-centered enclosing disks have radii 9.554 and 7.316 mm and clearance 3.795 mm. These are distinct from the 0.25 mm gap in the circular study.

## Construction and checks

The local GHOST P1 boundary operator, dielectric/PEC formulation and physical geometry are held fixed. Instead of Fourier transforming plane-wave far fields, this experiment weakly integrates the incident waves `h_m J_m(kr) exp(i m theta)` and their normal derivatives along each element; `h_m = abs(H_m^(2)(k R))` and R is that body's enclosing radius. A single dense solve per polarization obtains one column of boundary densities per incident mode. The outgoing map is recovered with the conjugate weak Bessel moments for the single- and double-layer densities, including the bare-amplitude factor `1/(-4i)`. Translation is divided by both bodies' radial scale factors. Coupling, monostatic incidence, phase, and far projection use the same conventions as the first experiment. Local shapes are rebuilt within each fresh process. The isolated probe intercepts the assembled local matrix and production RHS/projection layout in the research process and solves it directly with SciPy; no edit to the application is required.

- At L=7, fields agree with the original far-sample construction to 2.86e−13 (TE) and 6.17e−13 (TM). Far-sample instability rises steeply at higher L; the directly integrated local map stays well conditioned through L=48 on this pair.
- At six local panels per input edge, L=19→48 changed the fields by 1.11e−8 / 2.24e−9 of channel peak. At 24 panels per edge, L=19→32 gave 1.14e−8 / 2.12e−9; raising the projection quadrature 32→48 at fixed mesh and L gave differences below 7e−16. At L=19, increasing local mesh density reduced the discrepancy to the refined global reference as follows.

| Local P1 subdivisions per edge | TE discrepancy | TM discrepancy |
|---:|---:|---:|
| 6 | 0.05317% | 0.01114% |
| 12 | 0.01561% | 0.00309% |
| 24 | 0.00165% | 0.000301% |
| 48 | 0.00117% | 0.000558% |

The cutoff and quadrature sweeps distinguish stable angular recovery from residual spatial discretization error. The final rows are within the scale of the reference's own refinement changes. They do not supply a physical field bound.

- On the coarse closer pair, L=19 took 0.532 s from geometry read through numerical export, 1.157 s including process startup, and 102.8 MiB peak RSS. L=48 took 0.896 s internally and peaked at 109.6 MiB. These single runs charge local map construction and both polarizations. They omit shipping-style mesh search and certification. The earlier twenty-body and six-body timings with both local meshes belong to the far-sampled method.
- The direct method also ran on the twenty literal polygons at 15 GHz, L=19, 16 local panels per edge, in 2.10 s from read through export / 128.2 MiB. Peak discrepancies from the existing monolithic reference were 0.0347% TE and 0.0249% TM, comparable to that reference's own mesh uncertainty. This was a single-cost/accuracy check.
- The physically disjoint elongated control still refuses. Its actual gap is 5.272 mm, but the enclosing disks overlap by 21.947 mm. Direct integration repairs the local map conditioning, while the convergence region of the Graf translation still restricts the global decomposition.

**Decision.** Pursue directly integrated scaled modes for separated clusters. The specific order-19 far-field-recovery failure is explained and corrected on the tested inputs. A supported route still needs independent-code checks, end-to-end quality enforcement with refusals, robust component recognition/clustering, high-frequency and high-contrast stress tests, and representative user workloads. This implementation assumes a positive-radius P1 element quadrature, one closed PEC or homogeneous dielectric region per component, double precision and disjoint enclosing disks. Source order, extreme Bessel scaling, irregular components, and Windows remain untested. It uses a research hook into private solver internals, bypassing the usual local solve/acceptance path; local residuals and scaled global conditions are recorded explicitly.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python sweep.py "$GRIM_REPO"
python sweep.py "$GRIM_REPO" --finish
python refine_reference.py "$GRIM_REPO"
python verify.py > summary.json
```

Every returned result has both raw complex fields and a fresh-process record in `results/`. The independent monolithic reference uses the adjacent literal-input driver. The previous far-sample fields are read from the adjacent study. All distances and error values are recomputed by `verify.py`.
