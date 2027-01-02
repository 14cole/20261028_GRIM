# Coupled solver trial · stop at step 1

**The existing coupling scheme misses the 24 GB target at 10 GHz.** The [trial](https://github.com/14cole/20261028_GRIM/blob/013e9a54b870e5fcdcd420dc47fd2c5656004850/orchestration/cross_review/coupled_solver_trial.md) requires three of five vehicles. All five exceed the limit in the in-memory model. Even giving it free storage for every triangle matrix, every far interaction and all solve workspaces leaves at most **one** candidate, `cad_codex`. Its near coupling tables take 9.27 GB, but its complete estimate is 54.99 GB.

The decisive cost is storing how the circular parts of the hull interact with the fins and the strips of skin around their roots. With two sets of fins there are four cuts through the hull. The [earlier 10 GHz result](../PO_REVIEW_18/R4/method.md) had two cuts, a short belt and four identical sectors. The new drawings lose most of that reuse.

![Near coupling tables at 10 GHz. Four bars exceed 24 GB even with the wall and root triangles removed.](memory.png)

**Check on the choice of belt.** Keep only triangles with all three vertices more than 1 mm beyond the barrel radius, dropping even the roots. The near tables alone still take 27.01 GB for seven fins, 47.88 for canards, 63.08 for cruise and 52.55 for cruciform. Separately, halving the storage of the original near tables would still leave three over budget. These checks apply to the specified mesh and the existing 12-order table layout. They do not rule out a different coupling algorithm.

## Cost estimates for the bare-metal grid

Each plan budgets 724 directions in VV and HH, or 1,448 comparisons. **Zero looks were solved.** The stop rule ends the trial before field calculations, control refinement and coatings. Misses, control exclusions and elevation-zero plots are unavailable. Accuracy and speed at equal accuracy remain unknown.

C means coupled and F means the full-wave solver. N counts current coefficients before elimination. Time includes mesh preparation. RAM and temporary disk are decimal GB. F/C divides the two time forecasts, with 3× required. Near is just the portion of C RAM plotted above. Dashes mean untested.

| Body | GHz | Skin | Looks solved | Misses | Worst dB | C N | C min | C RAM | C disk | F N | F min | F RAM | F disk | F/C | Near |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cad_codex | 3 | bare | 0 | — | — | 29,287 | 1.5 | 1.72 | 0.00 | 28,221 | 7.9 | 3.86 | 3.62 | 5.26× | 0.42 |
| cad_codex | 6 | bare | 0 | — | — | 72,525 | 16.7 | 11.17 | 0.00 | 102,492 | 110.8 | 17.80 | 23.50 | 6.65× | 2.45 |
| cad_codex | 10 | bare | 0 | — | — | 157,927 | 150.6 | 54.99 | 0.00 | 261,495 | 818.3 | 24.00 | 91.39 | 5.44× | 9.27 |
| cad_canards | 3 | bare | 0 | — | — | 34,454 | 15.5 | 14.82 | 0.00 | 29,385 | 8.6 | 4.05 | 3.84 | 0.55× | 3.33 |
| cad_canards | 6 | bare | 0 | — | — | 95,690 | 264.7 | 119.38 | 0.00 | 103,431 | 113.0 | 18.02 | 23.81 | 0.43× | 16.44 |
| cad_canards | 10 | bare | 0 | — | — | 226,381 | 3,547.4 | 758.88 | 0.00 | 289,848 | 1,021.7 | 24.00 | 106.10 | 0.29× | 71.12 |
| cad_cruise | 3 | bare | 0 | — | — | 41,989 | 25.5 | 21.91 | 0.00 | 39,861 | 15.9 | 5.91 | 5.98 | 0.62× | 4.33 |
| cad_cruise | 6 | bare | 0 | — | — | 119,607 | 475.6 | 185.47 | 0.00 | 143,214 | 223.8 | 24.00 | 38.17 | 0.47× | 25.89 |
| cad_cruise | 10 | bare | 0 | — | — | 291,241 | 6,838.2 | 1,177.92 | 0.00 | 400,896 | 2,034.9 | 24.00 | 169.81 | 0.30× | 99.81 |
| cad_cruciform | 3 | bare | 0 | — | — | 49,568 | 63.4 | 41.90 | 0.00 | 47,241 | 22.5 | 7.32 | 7.65 | 0.36× | 4.96 |
| cad_cruciform | 6 | bare | 0 | — | — | 149,649 | 1,406.3 | 400.32 | 0.00 | 160,779 | 288.1 | 24.00 | 45.14 | 0.20× | 26.78 |
| cad_cruciform | 10 | bare | 0 | — | — | 364,355 | 20,297.9 | 2,582.05 | 0.00 | 433,659 | 2,405.3 | 24.00 | 190.29 | 0.12× | 106.25 |
| seven fins | 3 | bare | 0 | — | — | 32,123 | 5.3 | 5.31 | 0.00 | 29,367 | 4.2 | 2.05 | 4.17 | 0.79× | 1.54 |
| seven fins | 6 | bare | 0 | — | — | 87,705 | 74.2 | 40.03 | 0.00 | 99,840 | 50.3 | 7.60 | 21.19 | 0.68× | 9.64 |
| seven fins | 10 | bare | 0 | — | — | 205,777 | 862.5 | 238.20 | 0.00 | 275,283 | 411.3 | 24.00 | 84.83 | 0.48× | 42.02 |

**What was measured.** I built all 15 meshes and ran the [full-wave planner](https://github.com/14cole/20261028_GRIM/tree/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE). I checked that all five oriented triangle arrays match its archived vehicle hashes. The host was Linux on an EPYC 9V74 with 16 GiB RAM, affinity to four CPUs and a four-core quota. I measured elapsed time through mesh preparation and planning only. Solver minutes, peak memory and disk are forecasts. Over-budget C minutes describe hypothetical runs with sufficient RAM. The time comparison cannot establish a desktop speedup.

**Full-wave limits.** At 10 GHz all except `cad_codex` hit the shipping mesher's intermediate triangle limit. For counting only, [the script](mesh.py) retries that error with four times the intermediate limit and the same mesh settings. The final meshes have 174,330 to 289,106 triangles. The stock planner refuses those four jobs without this allowance. Timing includes the successful planning pass. The 24.00 GB entries reflect the planner moving completed factors to disk at the target budget. Actual ranks can exceed the allowance. Peak scratch forecasts reach 190.29 GB. No large factors were written.

## How to repeat the count

From the trial branch at the repository root on Linux x86-64, with Git, tar, Python 3.12, NumPy 2.3.5 and SciPy 1.17.0, repeat the one-mirror case with

```sh
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 taskset -c 0-3 python -B COUPLED_TRIAL/trial.py --live --case seven 10
```

Use four available CPUs if their numbers differ. The script reads the pinned commits through Git, fetching missing inputs from origin, and works in a temporary directory. Omit `--case seven 10` for the entire grid. Use `python -B COUPLED_TRIAL/trial.py --check` for an offline check of all rows against [the saved counts](plans.json). [Plot script](plot.py) uses Matplotlib. I repeated the seven-fin 10 GHz plan from Git and recovered the same dimensions and storage.

## Counting rules and uncertainty

- **One mesh rule.** Use the [four supplied drawings](https://github.com/14cole/20261028_GRIM/tree/013e9a54b870e5fcdcd420dc47fd2c5656004850/orchestration/reviews/accuracy_goal/drawings) and the [one-mirror construction](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/checks/vehicle_sizes.py). Use the handoff's standard 3 GHz settings everywhere, spacing 0.154 wavelength, grading 0.50, fin and tip refinement, magnetic share 0.01, original axes and automatic symmetry detection. Both counts use two mirror sectors for seven fins and one sector for each other drawing. No CAD symmetrization or quarter-turn repetition. The 0.208-wavelength large survey meshes [missed 31 to 46 bare looks](https://github.com/14cole/20261028_GRIM/blob/013e9a54b870e5fcdcd420dc47fd2c5656004850/orchestration/reviews/codex_full_wave/README.md).
- **Coupled geometry.** Use the full-wave triangles as a density estimate. Take one belt per group of overlapping fins, extending one target mesh spacing beyond each root interval. Include outboard overhangs. Count one flux per distinct edge, including exposed seam edges. The centroid cut is a proxy. A field solve would need circular seams, a new conforming mesh and support for multiple belts. The prior crossed-patch projection and fourfold solver cannot run these drawings as supplied.
- **Rings.** Revolve the hull's outer piecewise linear profile including its base. Subdivide each surviving segment to at most 3.175 mm at 10 GHz, scaled with wavelength. Use orders from −M through M with M = max(24, ceil(kR + 18)), R the barrel radius. For L meridian intervals the [GHOST endpoint masks](../tools/GHOST/ghost_backend/bor/solver.py) give (2L − 2)(2M + 1) + 4 free ring coefficients in addition to the belt fluxes. The spacing and order rule approximate the previous resolution. No convergence claim is implied for replacing faceted skin with rings.
- **Memory test.** [Round 6](../PO_REVIEW_6/R5/mix.py) shares seven-point triangle samples by radius and axial position rounded to 13 decimals. Count these unique pairs directly on each mesh. Use five Gauss points per meridian interval. Keep only points within 130 mm axially of a belt for the near test, extending the [Round 7 rule](../PO_REVIEW_7/R4/compress.py) to each cut. Multiply the two counts by [12 simultaneous orders](../PO_REVIEW_18/R4/shell18.py) and 16 bytes per complex double. For example, seven fins need 282,007 × 776 × 12 × 16 = 42,016,786,944 bytes. Triangle compression cannot remove this array. The full estimate also allows up to 41 far rows per piece, the dense sector matrices, the largest update, modal couplings, drives and fit work. It uses the [Round 19 in-memory path](../PO_REVIEW_19/R4/solve19.py) with no matrix scratch files. Transient allocation and library overhead can raise the peak.
- **Time model.** [The calculation](trial.py) scales triangle assembly by triangle pairs per symmetry sector. It fits the remaining assembly time to table entries and dense elimination work using [Round 18 A at 10 GHz](../PO_REVIEW_18/R4/center.npz) and [Round 19 D at 7 GHz](../PO_REVIEW_19/R4/D7.npz). It allows for 192 interior sites at weight one and credits ideal four-way scaling of the earlier single-thread assembly. Dense LU and substitution use the full-wave planner's four-thread rates. This extrapolation omits some fit and diagnostic work. The full-wave forecast uses axial compression, packed scratch and the planner's transfer charge reapplied at 24 GB. The forecasts are rough. For example, the [archived seven-fin 10 GHz B survey](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/results/vehicle_pairs.jsonl) forecast 5,133 s with meshing and ran in 1,426 s. **The stop depends on storage alone.**

Trial branch `codex/coupled-solver-trial` from `7b06cf23`. No changes to GRIM and no pull request.
