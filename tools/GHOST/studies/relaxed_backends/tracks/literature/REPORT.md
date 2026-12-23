# Fast direct and compressed methods for the 2D backend: literature survey

Question: at 20-40 thousand unknowns on curves, hundreds of right-hand sides and 5-6 digits, what would beat
the present eta-admissible H-matrix plus HODLR preconditioner in RAM?

## 1. How far each statement can be trusted

arxiv.org and www.colorado.edu are blocked in this session, both from the shell and from the fetch tool. **No paper was
read in full.** Everything online comes from web-search result summaries.

| Mark | Meaning |
|---|---|
| V | Paper record and the quoted claim both appeared in a search result (summary or abstract, not the full text) |
| B | Paper exists online; the technical statement next to it is from memory and was not confirmed |
| M | From memory only, nothing confirmed online |
| D | Computed here or derived here. It is a kernel-rank model, not a solver measurement |

Numbers in papers' tables (storage per unknown, ranks, timings) could mostly not be retrieved. Missing ones are said to be missing.

## 2. Answer

1. **Recursive skeletonization used as the solver, not as a preconditioner, is the best-supported route to a large RAM cut.**
   It stores no near-field blocks and no operator. Modelled factor (D): about 4-5 kB per unknown and polarization in
   complex128 at 1e-6 to 1e-7, half that in complex64. Production keeps 38.7 kB (operator) + 22.2 kB (inverse) per unknown
   over both polarizations on airfoil:3 (measured, `runs/h.airfoil:3.compressed.json`), i.e. about 30 kB per polarization.
   That is a modelled factor of about 6 in the same precision and 12 in complex64. It has **not** been shown on the real coefficients.
2. **Factors need not be kept at all.** Loads and receivers are known in advance, so they can be eliminated during the sweep.
   Modelled active memory is a few MB (D). Densities, refinement and the condition estimate are lost.
3. **Looser tolerance plus complex64 on the existing format is the low-risk step**, but the dense near field sets a floor.
4. **Butterfly, directional, tensor-train, flat BLR and characteristic-basis methods do not fit this problem** (section 5).

The target needs care: 1e-4 dB is 1.15e-5 of the *local* field. At 40 dB below the peak that is 1.15e-7 of the peak.
Holding 1e-4 dB there puts the tolerance near 1e-7, which is also where complex64 rounding (6e-8) starts to matter.

## 3. What was computed here (D)

`rank_model.py`, `rank_model_deep.py`: pointwise samples of the combined S + g*D multi-region operator on the real
airfoil.geo interfaces and materials. Ranks of each bisection box against everything outside it (weak admissibility).
It is not the production Galerkin discretization. Calibration: at 3 GHz and 1e-8 the model gives 16.6 kB per unknown for a HODLR
factor; production's inverse at 1e-8 measures 11.1 kB per polarization. **The model is about 1.5 times too high for HODLR.**
The recursive-skeletonization figures have no such check.

Rank at 10 GHz for boxes of the same physical size (chord fraction 1/8, k0*D = 9.5), larger of row and column:

| Unknowns in model | 1e-6 | 1e-7 | 1e-12 | 1e-6 relative to block norm |
|---|---|---|---|---|
| 2,434 | 59 | 66 | 103 | 58 |
| 4,528 | 72 | 80 | 126 | 68 |
| 8,908 | 82 | 94 | 153 | 75 |

- **Low accuracy helps by a factor near 1.8 in rank**, 1e-12 to 1e-6. It does not help dense near blocks at all.
- **Rank grows with mesh refinement, by about 7-13 per doubling.** A cut crosses all coated interfaces, top and bottom, and each
  crossing adds logarithmic terms. I first suspected a scaling artifact of the cutoff; the last column shows it is real.
- **Rank does not grow with frequency in this range.** At 4,528 unknowns and 1e-6 the largest level mean is 78 at 3 GHz and 72 at 10 GHz.
  The full chord is only k0*D = 63 at 10 GHz (10 wavelengths).

Modelled storage (`storage_model.py`), kB per unknown and polarization. N = 28,887 for airfoil:10 is 8,666 scaled linearly, not a mesh count.

| Case | N | eps | HODLR c128 | RS factor c128 | RS factor c64 | RS c64, MB | RS, factors discarded, MB (c128) |
|---|---|---|---|---|---|---|---|
| 1 GHz | 2,996 | 1e-7 | 13.7 | 5.7 | 2.8 | 8.5 | 3.9 |
| 3 GHz | 8,666 | 1e-6 | 13.2 | 4.5 | 2.2 | 19 | 3.1 |
| 3 GHz | 8,666 | 1e-7 | 15.0 | 5.0 | 2.5 | 22 | 4.0 |
| 3 GHz | 8,666 | 1e-12 | 22.9 | 7.6 | 3.8 | 33 | 9.3 |
| 10 GHz | 28,887 | 1e-7 | 16.2 | 4.2 | 2.1 | 60 | 3.6 |

The 10 GHz row extrapolates 4,528-unknown ranks and ignores the growth above, so it is somewhat low. The last column counts
active matrices only, not workspaces, kernel tables or Python itself, which will then dominate the process peak.

Load rank (`rhs_rank.py`), 361 angles, value and flux on the outer interfaces:

| GHz | kD | 1e-5 | 1e-6 | 1e-7 |
|---|---|---|---|---|
| 1 | 6.3 | 17 | 19 | 21 |
| 3 | 19 | 29 | 32 | 35 |
| 10 | 63 | 63 | 67 | 71 |
| 20 | 126 | 107 | 113 | 117 |

About kD plus a slowly growing margin. The solver already compresses loads, so a looser tolerance gains almost nothing here.

Closed sub-body resonance (`resonance_check.py`): a circle carrying S + g*D sources, near zeros of J_n(ka), cutoff 1e-7.

| ka | Distance to resonance | Monopoles on the contour: residual | largest coefficient | ID of the actual combined columns: residual | largest coefficient |
|---|---|---|---|---|---|
| 2.35 | 5e-2 | 9e-7 | 2.7 | 3e-8 | 1.0 |
| 2.4047 | 1.3e-4 | 9e-7 | 51 | 3e-8 | 1.7 |
| 2.404825 | 5.6e-7 | 9e-7 | 1.1e4 | 3e-8 | 1.7 |
| 10.17346813506 | about 0 | **0.73** | 0.9 | 5e-8 | 1.6 |

Point skeletons that reuse only monopoles, or sample only the trace, fail at resonance (trace-only residual 1.0 in the last row).
Compressing the actual combined columns, or sampling a Robin combination of trace and flux, shows no resonance (residual at most 1e-7).

## 4. Methods

`r` = off-diagonal rank, `n` = unknowns, curve problems. "Multi-region" = lossy transmission plus sheets.

### 4.1 Skeletonization family

| Method, reference | Storage / work on curves | kD dependence | Low accuracy | Multi-region | Risk in NumPy | Stability |
|---|---|---|---|---|---|---|
| Fast direct solver with proxy contours: Martinsson, Rokhlin, JCP 205 (2005) 1-23 [1] | O(n) for non-oscillatory kernels; about n log^2 n as first described in a 2004 talk (V) | Rank grows with electrical size | Rank ~ log(1/eps) | Yes, if every density kind is in the compression set (D) | Medium | Local inverses may be ill-conditioned |
| Same, elongated scatterers: Martinsson, Rokhlin, JCP 221 (2007) 288-302 [2] | O(n); 3,000-wavelength example at five digits in minutes on a desktop (V, abstract) | Ranks grow logarithmically with length; 20-40 reported (V, secondary) | Shown at five digits | Shown for simpler bodies | Medium | - |
| Direct solution for elongated 2D objects: Michielssen, Boag, Chew, IEE Proc. MAP 143 (1996) 277-283 [3] | Memory O(n log n), work O(n log^2 n) (V) | Relies on elongation | - | TM and TE, 2D (V) | Medium | - |
| Recursive skeletonization: Ho, Greengard, SISC (2012) A2507-A2532 [4] | O(n) both phases, 2D, low frequency (V) | Tests at omega = 10, eps = 1e-9; "viable up to omega ~ 200" in 2D (V) | Tunable | Used for multi-material periodic scattering with triple points [5] (V) | Medium; FLAM is a MATLAB reference, GPLv3 [6] (V) | See section 6 |
| HBS inversion: Gillman, Young, Martinsson, Front. Math. China 7 (2012) 217-247 [7] | O(n), non-oscillatory (V) | Efficient at long and intermediate wavelengths, "prohibitively slow" as wavelength shrinks (V) | Tests at 1e-10 (V) | As above | Medium | Intermediate matrices "often become ill-conditioned" when not symmetric definite; spurious resonances named (V) |
| HSS / ULV analysis: Xi, Xia, SIMAX (2016) [8] | Same class | Same | - | - | Medium | ULV backward stable; explicit HSS inversion less stable (V) |
| Strong skeletonization RS-S: Minden, Ho, Damle, Ying, MMS (2017) [9] | O(n) under rank assumptions (V), larger constant: near-neighbour Schur blocks are stored (B) | Smaller ranks than weak | Described for moderate accuracy (V) | Yes | High: fill bookkeeping | Little theory |
| FMM-LU: Sushnikova, Greengard, O'Neil, Rachh, MMS 21 (2023) 1570-1601 [10] | O(n) solve, 3D surfaces, not highly oscillatory (V) | Struggles at high frequency (V) | - | - | High | Proxy compression does not need a uniquely solvable interior problem (V) |
| HIF: Ho, Ying, CPAM (2016) [11] | Quasilinear, by reducing 2D/3D to quasi-1D (V) | Low frequency | Also a preconditioner (V) | - | High | No gain on a curve, which is already 1D (D) |
| Inverse FMM: Coulier, Pouransari, Darve [12] | Near-linear, tunable (V) | 3D Helmholtz BEM preconditioner exists (V) | Built for it | - | High | - |

A source in this family states that weak admissibility is "more or less optimal" for boundary integral equations in 2D, not in 3D (V, [10]).
Hackbusch, Khoromskij, Kriemann, Computing 73 (2004) 207-243 [13] reach the same view for one-dimensional manifolds (V).

### 4.2 Merging scattering matrices

| Method, reference | Storage / work | Notes for this code |
|---|---|---|
| Bremer, JCP 231 (2012) 1879-1899 [14]: 2D curves with corners | Scattering matrices of corner regions are compressed, then combined recursively (V) | Closest precedent for coated airfoils with junctions. Uses L2 scaling to avoid ill-conditioning (V) |
| Bremer, Gillman, Martinsson, BIT (2015) [15]: surfaces | Often O(n^1.5) (V) | Same idea in 3D |
| Chew, Lu, TAP 41 (1993) 897-904 [16] (Huygens equivalence); recursive aggregate T-matrix | CPU ~ n^1.5 for the volume equation (V); an interaction-matrix variant is O(n^2) in 2D (V) | T-matrices in cylindrical waves need circumscribing circles, a poor match for bodies this thin (M) |
| Li, Chew, TAP 55 (2007) 130-138 [17], equivalence-principle domain decomposition | Fewer unknowns on enclosing surfaces (V) | Adds artificial closed surfaces. Interior resonance of those surfaces is a known concern (M; searched, not confirmed) |
| Elimination of loads during factorization: MUMPS ICNTL(32) (V) | Avoids keeping factors for the forward step | MUMPS documents that this **disables iterative refinement** (V) |

### 4.3 High-frequency formats

| Method, reference | Storage / work | Verdict here |
|---|---|---|
| Butterfly HSS for 2D scattering: Liu, Guo, Michielssen, AWPL 16 (2017) 1179-1183 [18] | Memory O(n log^2 n), work O(n^1.5 log n); 10,000 wavelengths, 5 million unknowns (V) | Pays when kD is large at fixed points per wavelength. Here kD < 130 and meshes are far finer than the air wavelength |
| Butterfly H-LU: Guo, Liu, Hu, Michielssen, TAP 65 (2017) 4742-4750 [19]; randomized: Liu et al., SISC 43(2) [20]; open 2D surfaces, arXiv 1901.11371 | Same class (V) | ButterflyPACK is Fortran/C++ (V). No published crossover against low rank was found |
| Directional: Engquist, Ying, CMS 7 (2009) 327-345 [21]; Bebendorf, Kuske, Venn, Numer. Math. 130 (2015) 1-34 [22]; Boerm, NLAA (2017, 2024) [23] | O(n log n) type products (V) | Fast products only, a solver is still needed. At high accuracy the recompression weights can need more storage than the matrix (V, [23]) |
| Directional preconditioner, 2D: Ying, MMS 13 (2015) 829-846 [24] | Nearly frequency-independent iteration counts (V) | Of interest only well above the present sizes |
| Low/high-frequency H and H2: Banjai, Hackbusch, IMAJNA 28 (2008) 46-79 [25] | Almost linear (V) | Reports unusable multipole blocks from instability; those are switched to H-matrix form (V) |
| Rank bounds: Engquist, Zhao, CPAM 71 (2018) [26]; Chaillat, Desiderio, Ciarlet, JCP 351 (2017) 165-186 [27] | Rank rises with frequency; standard H not optimal for oscillatory kernels (V) | [27] also gives a simple estimator that certifies an H-LU solution (V) |

### 4.4 Precision, blocks and iterations

| Method, reference | What is known | Verdict here |
|---|---|---|
| Mixed-precision BLR: Amestoy, Boiteau, Buttari, Gerest, Jezequel, L'Excellent, Mary, IMAJNA 43 (2023) 2198-2227 [28] | Up to 2.8 times less storage at 1e-9 with three precisions (V); up to 40% in a first MUMPS version (V, slides) | Transfers directly: weak singular directions go to low precision |
| Mixed-precision HODLR: Carson, Chen, Liu, SISC (2025) [29] | Error growth from low-precision off-diagonal factors bounded by a factor of 2; product and LU remain stable (V) | Direct support for complex64 factors |
| Hybrid H with adaptive precision: Carson, Khan, arXiv 2604.09147 [30] | Up to 11 times less storage, 3D kernels, against uniform-double standard H (V) | Preprint; kernels differ |
| Packed formats: Kriemann, arXiv 2308.10960 and 2405.03456 [31]; integer quantization, arXiv 2610.40134 [32] | Beats IEEE mixed precision (V); up to 5.7 times against FP64 low-rank factors (V) | Unpacking cost in NumPy is a concern |
| BLR LU stability: Higham, Mary, IMAJNA (2021 online) [33] | Backward error a modest constant times the threshold; prefer a **global** threshold (V) | Use one absolute threshold per system |
| Flat BLR complexity (Amestoy, Buttari, L'Excellent, Mary) | Superlinear; multilevel variant exists (V). Dense storage O(n^1.5) (M) | Simple, but not smaller than HODLR at these sizes |
| GMRES-IR: Carson, Higham, SISC 40 (2018) [34]; with BLR in MUMPS: Amestoy et al., TOMS 49 (2023) [35] | GMRES weakens the condition limit (V). Memory gains 1.14 to 2 times, quoted by a survey (V) | Needs a retained operator, which is the larger part here. Helps the dense backend more |
| Relaxed Krylov: van den Eshof, Sleijpen (2004); Simoncini, Szyld (2003); Wang, Layton, Barba (2022) [36] | 1.5-3.3 times faster, Laplace and Stokes (V) | Saves time, not RAM |

### 4.5 Load compression and reduced models

| Method, reference | What is known | Verdict here |
|---|---|---|
| Degrees of freedom: Bucci, Franceschetti, TAP 37 (1989) 918-926 [37] | Error drops in a step past the spatial bandwidth (V); 2ka for a circle (V) | Matches the load ranks in section 3 |
| ACA with load compression: Shaeffer, TAP 56 (2008) 2306-2313 [38] | Monostatic load and current blocks are low rank (V) | Already in the solver |
| Compressed block decomposition: Heldring et al. [39] | Superlinear storage; the exponent was garbled in the result (not verified) | No advantage |
| Reduced basis: Fares, Hesthaven, Maday, Stamm, JCP 230 (2011) 5532-5555 [40]; angular sweep, arXiv 2610.10917 | Few basis solutions (V); 39 in one example (V) | No gain once a direct factor exists; possible for frequency sweeps |
| Multi-frequency skeletons: Gopal, Martinsson, "Broadband recursive skeletonization" (2022) [41] | One set of skeletons serves several frequencies (V, talk abstract) | A real time saver for sweeps, after the single-frequency solver works |
| Characteristic basis functions: Lucente, Monorchio, Mittra, TAP 56 (2008) 999-1007 [42] | Many excitations at small extra cost (V); adding plane waves stops improving accuracy (V) | No error control at 1e-5. Skeletonization is the error-controlled version |

### 4.6 Other formats

| Method, reference | What is known | Verdict here |
|---|---|---|
| Quantized tensor train: Corona, Rahimian, Zorin, JCP (2017) 145-169 [43] | Small-memory preconditioner, Laplace examples (V) | Oscillatory kernels on graded, multi-interface meshes are untested as far as found |
| Black-box HBS from products: Levitt, Martinsson, arXiv 2205.02990 [44] | Linear, no entry evaluation (V); about 6r stored vectors (V). SISC 2024 record not confirmed | Vectors alone at n = 28,887 and r = 80 would be about 220 MB (D). Good independent check, not the smallest |
| Randomized strong skeletonization: Yesypenko, Martinsson, J. Sci. Comput. 106:63 (2026) [45] | Compresses and factors from products only (V) | Same remark |
| Proxy points: Xing, Chow (SIMAX) [46]; Ye, Xia, Ying, SIMAX (2020) [47]; H2Pack: Huang, Xing, Chow, TOMS (2020) [48] | Error decays exponentially with proxy count for separated sets (V). H2Pack is for **non-oscillatory** kernels (V) | Use the idea, not the library. Nested bases shrink only the far part; dense near blocks and a preconditioner remain |
| Goal-oriented: Pierce, Giles, SIAM Rev. 42 (2000) 247-264 [49]; Feischl et al., Numer. Math. 132 (2016) 541-567 [50]; Harbrecht, Moor | Corrected functional has an error of primal error times adjoint error (V). Goal-oriented BEM with acoustic scattering exists (V) | No published adjoint certificate for monostatic RCS was found |
| Variational far field: Peterson, Wilton, Jorgenson, TAP 44 (1996) 500-503 [51]; Wandzura, MOTL 4 (1991) 199-200 | Moment-method outputs are second-order accurate, Galerkin or not (V) | Supports the correction below |

Adjoint correction (D, algebra): with an approximate solution x, approximate adjoint y and residual s = b - A x, the output c^T x + y^T s has
error (y* - y)^T s, a product of two small quantities. It needs a residual against an accurate operator. That operator can be streamed
once without being stored, at the cost of one full dense assembly. This makes it a certificate more than a RAM saver.

2D multi-region skeletonization is active: Matsumoto's solvers (arXiv 2603.09381, 2512.14193, 2607.00790) use proxies with transmission
formulations, report compression to a size set by frequency times diameter, and drop interior terms between separate bodies (V).
None of the results describes thin multilayer coatings with sheets. **That combination appears untested in what I could find.**

## 5. Ranking for this code base

| Rank | Option | RAM effect | Basis | Risk |
|---|---|---|---|---|
| 1 | Present format, tolerance near 1e-7, complex64 factors and near blocks | About 2.8 times less on operator + inverse. Another track measured 52.9 to 18.6 kB per unknown on airfoil:1: 3.2e-5 dB (VV) and 7.1e-5 dB (HH) over all 361 angles, peak-normalized error 3.1e-7 and 2.0e-6 (`tracks/loosen/runs_explore/airfoil:1.t7s2.json`, one exploratory run, one small case) | Measured elsewhere, [28][29] | Low |
| 2 | Recursive skeletonization LU as the solver, no retained operator | About 6 times in complex128, 12 in complex64 against production factors | Model (D), [1][2][4][7] | Medium |
| 3 | Option 2 with loads and receivers eliminated in the sweep and factors discarded | Active matrices of a few MB; process floor dominates | Model (D), [14], MUMPS precedent | Medium; needs option 2 first |
| 4 | Adjoint correction or streamed residual as a certificate for 2 and 3 | None | Algebra, [49][51] | Low |
| 5 | Broadband skeletons for frequency sweeps | None; saves time | [41] | Medium |
| 6 | RS-S, if near-touching cuts make weak ranks too large | Uncertain | [9] | High |
| 7 | Black-box HBS as an independent check of 2 | None | [44] | Medium |
| - | Not recommended: butterfly, directional, HIF, inverse FMM, flat BLR, tensor train, characteristic basis, equivalence surfaces | | Section 4 | |

Option 1 is worth shipping first. Option 2 decides whether the larger cut is real, and its first test should be small: compress real coefficient
blocks of airfoil:1 and airfoil:3 and compare the ranks with section 3 before writing any factorization.

## 6. Pitfalls a prototype should test

1. **Closed-subdomain resonance.** Compress actual combined columns, and rows holding both trace and flux. Never reuse skeleton nodes as plain
   monopoles for S, D and W together. Test: sweep k through a zero of J_n(ka) for a closed sub-body and watch the largest ID coefficient. (D, [7])
2. **Ill-conditioned eliminated blocks.** This is separate from item 1. Record the condition of every redundant block; keep badly conditioned pivots
   active. Prefer an LU/ULV form over explicit inverses. ([7][8])
3. **Weak-admissibility rank growth.** Measure rank under mesh refinement at fixed frequency, not only against frequency. (D)
4. **Near-touching interfaces.** Cluster by position so all coated interfaces at one chord station share a box. A cut running *along* a thin gap
   is the bad case. Proxy theory assumes separated sets ([46][47]), so nearby outside points must be sampled directly. No literature on thin coatings with
   fast direct solvers was found.
5. **Proxies must cover every region wavenumber** and every operator (S, D, K', W). A lossy layer's proxy field decays strongly; scale it before the ID.
6. **Single precision.** Assemble and compress in complex128, store in complex64. W has cancelling derivative terms. In item 1, amplification of 1e4 times
   6e-8 already gives 6e-4. Published HODLR theory covers storage and LU [29], not Woodbury inversion; a 2025 note says Woodbury can be
   unstable even when both matrices are well-conditioned (V; probably arXiv 2504.04554, link not confirmed).
7. **Error at nulls.** Report error over all angles and within 40 dB. A 1e-6 peak-normalized error is 9e-4 dB at 40 dB down.
8. **Thresholds.** Use one global absolute threshold after row and column scaling, not one per block. ([33])
9. **Elongated bodies.** Favourable, but only if the bisection cuts across the chord. Test two parallel long bodies as the adverse case.
10. **No residual check.** Without a retained operator, refinement and backward-error gates disappear. Options: exact sample rows, a second tolerance,
    bistatic reciprocity, streamed residual. Agreement between two tolerances does not detect an error common to both.
11. **Open sheets and corners.** Graded meshes give uneven scaling. Use L2-type (square-root weight) scaling [14] and check sheet ends separately.
12. **Theory is thin.** The 2025 survey by Martinsson and O'Neil calls the stability of these factorizations "poorly understood" outside the symmetric
    positive definite case (V, [52]). Acceptance has to rest on tests.

## 7. Commands, failures, limits

```
cd /tmp/scratch/tracks/literature      # OPENBLAS_NUM_THREADS=1, nice -n 15
PY=/tmp/scratch/venv/bin/python
$PY rank_model.py 3 1600 rank_3_1600.json          # also 1, 3, 10 GHz with 4500
$PY rank_model_deep.py 10 9000 deep_10_9000.json 3 3    # GHz, unknowns, output, boxes per level, first level; also 2250, 4500 and 3 GHz 4500
$PY storage_model.py rank_1_4500.json rank_3_4500.json rank_10_4500.json
$PY rhs_rank.py ; $PY resonance_check.py resonance.json
```

- No solver was run by this track. No timing is quoted. The host load was 10-25, so run times in the JSONs mean nothing.
- Full texts were unreachable. To close the gaps, allow arxiv.org for the session and read [2], [4], [7], [9] and [28] for storage tables.
- An 18,000-unknown rank run was planned and dropped; growth beyond 8,908 unknowns is unmeasured.
- A first version of the deep script was empty after a bad edit; its output was discarded and the script rebuilt.
- The model omits quadrature, Galerkin testing, junction conditions, sheets and polynomial bases.

## 8. References

1. doi 10.1016/j.jcp.2004.10.033, https://www.colorado.edu/amath/sites/default/files/attached-files/2005_fast_direct.pdf
2. doi 10.1016/j.jcp.2006.06.037, https://www.sciencedirect.com/science/article/abs/pii/S0021999106002907
3. doi 10.1049/ip-map:19960400
4. doi 10.1137/120866683, https://arxiv.org/abs/1110.3105 (volume: 34 from memory; a group page prints 35)
5. Greengard, Ho, Lee, JCP 258 (2014) 738-751, https://arxiv.org/pdf/1307.7496
6. Ho, JOSS 5(51) (2020) 1906, doi 10.21105/joss.01906, https://github.com/klho/FLAM
7. doi 10.1007/s11464-012-0188-3, https://arxiv.org/abs/1105.5372
8. doi 10.1137/15M1026195
9. doi 10.1137/16M1095949, https://arxiv.org/abs/1609.08130, code https://github.com/fastalgorithms/strong-skel
10. doi 10.1137/22M1514040, https://arxiv.org/abs/2201.07325
11. doi 10.1002/cpa.21577, https://arxiv.org/pdf/1307.2666
12. https://arxiv.org/pdf/1508.01835
13. doi 10.1007/s00607-004-0080-4
14. doi 10.1016/j.jcp.2011.11.015, https://www.math.toronto.edu/bremer/papers/scattering.pdf
15. doi 10.1007/s10543-014-0508-y, https://arxiv.org/abs/1308.6643
16. https://experts.illinois.edu/en/publications/the-use-of-huygens-equivalence-principle-for-solving-the-volume-i/
17. doi 10.1109/tap.2006.888453
18. doi 10.1109/LAWP.2016.2626786, https://arxiv.org/abs/1608.01235
19. https://arxiv.org/pdf/1610.00042
20. https://arxiv.org/abs/2002.03400
21. https://arxiv.org/abs/0802.4115
22. doi 10.1007/s00211-014-0656-7
23. https://arxiv.org/pdf/1510.07087 ; doi 10.1002/nla.2575 (with Henningsen)
24. doi 10.1137/140985135, https://arxiv.org/pdf/1408.1578
25. https://core.ac.uk/download/85218425.pdf
26. https://ww3.math.ucla.edu/camreport/cam14-71.pdf
27. https://arxiv.org/abs/1706.09384
28. doi 10.1093/imanum/drac037, https://www.lip6.fr/Theo.Mary/doc/MixedBLR.pdf
29. doi 10.1137/24M1683925, https://arxiv.org/abs/2407.21637
30. https://arxiv.org/pdf/2604.09147
31. https://arxiv.org/abs/2308.10960 , https://arxiv.org/abs/2405.03456
32. https://arxiv.org/abs/2610.40134
33. doi 10.1093/imanum/drab020, https://hal.archives-ouvertes.fr/hal-02496325
34. https://eprints.maths.manchester.ac.uk/2629/1/cahi18.pdf
35. doi 10.1145/3582493, https://hal.archives-ouvertes.fr/hal-03536031
36. SIMAX 26(1) 2004; SISC 25(2) 2003; https://arxiv.org/abs/1506.05957
37. doi 10.1109/8.29386
38. doi 10.1109/TAP.2008.926739, https://ntrs.nasa.gov/api/citations/20080039649/downloads/20080039649.pdf
39. https://www.recercat.cat/handle/2072/195131
40. doi 10.1016/j.jcp.2011.03.023
41. doi 10.1007/978-3-031-20432-6_2
42. IEEE TAP 56(4) (2008) 999-1007
43. https://arxiv.org/pdf/1511.06029
44. https://arxiv.org/pdf/2205.02990
45. doi 10.1007/s10915-025-03157-9, https://arxiv.org/abs/2311.01451
46. https://arxiv.org/pdf/1811.04134
47. doi 10.1137/19M1247838, https://arxiv.org/pdf/1903.08821
48. https://faculty.cc.gatech.edu/~echow/pubs/h2pack.pdf
49. doi 10.1137/S0036144598349423
50. Numer. Math. 132(3) (2016) 541-567; Harbrecht, Moor: https://edoc.unibas.ch/71203
51. doi 10.1109/8.489301
52. https://arxiv.org/abs/2511.07773
