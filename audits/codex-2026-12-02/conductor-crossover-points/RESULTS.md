# Dense and Compressed on the 4,000-, 5,000- and 8,000-unknown conductor pentagon

Compressed finished first in all 12 paired comparisons. At 4,000 unknowns, it reduced solve time by 27.4% on a one-core team and 16.2% on a two-core team. At 8,000 the reductions grew to 61.9% and 52.2%. Peak process RSS was also lower by 59.7–80.3% across all sizes and both grants. The data support a starting preference below 6,000 on this fixed PEC fixture when both backends are admitted; 4,000 is the smallest new point. On the earlier 2,999-unknown point the winning method varied with host and CPU grant.

## Timing and RAM

Each pair measures a fresh full numerical solve in each forced backend on the same virtual machine. The two numbers per cell are the first and second round. The second round reversed both size order and which backend ran first. Percentages use the sum of the two elapsed times per backend. Peak resident memory is measured by the Linux process high-water mark, in MiB.

| Actual assembly and BLAS threads | Unknowns | Dense seconds | Compressed seconds | Time saved | Dense peak MiB | Compressed peak MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4,000 | 17.00 / 15.66 | 11.99 / 11.73 | 27.4% | 961 / 960 | 369 / 368 |
| 1 | 5,000 | 25.49 / 25.38 | 16.14 / 16.19 | 36.5% | 1396 / 1404 | 417 / 417 |
| 1 | 8,000 | 70.02 / 68.73 | 26.49 / 26.43 | 61.9% | 3284 / 3296 | 650 / 649 |
| 2 | 4,000 | 10.08 / 9.48 | 8.27 / 8.11 | 16.2% | 982 / 969 | 393 / 393 |
| 2 | 5,000 | 14.85 / 14.46 | 12.11 / 11.84 | 18.3% | 1411 / 1412 | 441 / 441 |
| 2 | 8,000 | 38.99 / 39.03 | 18.62 / 18.72 | 52.2% | 3291 / 3291 | 687 / 693 |

The four-slot job actually used two threads for assembly and both loaded BLAS pools. The one-slot job used one. Each grant ran on its own standard GitHub Linux VM, both Amazon EC2 m8id.xlarge, Intel Xeon 6975P-C, two physical cores and four logical CPUs. Every paired measurement was taken on one VM and both rounds of each grant used that same VM. The solve timer starts immediately before entering the executor and calling GHOST and stops on return. A second timer covers the entire fresh Python process through field and diagnostic writes; this measure favored Compressed in every pair, too (16.2–61.9% solve time; 17.9–61.6% process-to-export, minima and maxima over tested rows).

## Numerical checks and applicability

Each of the 24 solves produced 180 finite complex amplitudes per polarization over the same 0–358° monostatic grid. Both backends passed their fixed-mesh discrete-system quality gates. The largest angular difference divided by the Dense peak in that polarization was 1.37e-12. The maximum recorded linear residual was 1.99e-13 or less. Every second-round result was also compared with the first-round Dense field. Forced methods actually used conventional Dense and hierarchical Compressed respectively. The on-runner raw field archives were compared before runner teardown; only scalar diagnostics were exported.

This is one closed, homogeneous PEC pentagon, with P1 and 2 GHz fixed while panel count increases. Its Euclidean diameter is 0.34366 m (2.293 wavelengths), and its perimeter is 0.80249 m (5.354 wavelengths). The three meshes therefore have about 747, 934 and 1,494 panels per wavelength along the perimeter. These comparisons establish a time and RAM benefit on this strongly oversampled shape. Field agreement on the same mesh does not provide an independent physical field reference. Ordinary-frequency-scaled meshes, curved or multibody conductors, higher orders, and four or more physical cores require their own comparisons before a general delivery default follows.

## Evidence and reproduction

The product was the unmodified main revision 043e9c8ad97cc63ad45bbcf2dc9612b05ff69bd0. The predeclared method, sizes, order and numerical thresholds are in PLAN.md from 193d3d9. The measured research harness is d77a063, GitHub Actions run 46975295284. Both jobs loaded the packaged Linux near, far and table libraries. Their identities, product SHA, all 12 per-job quality and BLAS diagnostics, the separate wall times, RSS and field errors are in results/conductor-points-1 and results/conductor-points-4. The 1/4 suffixes are requested CPU grants. Original scalar artifact IDs were 15656343076 and 15657697865 respectively. Production files are unchanged.

Use a Linux host with at least the requested CPU slots, GHOST's pinned Python dependencies and this evidence directory. Set PRODUCT to main 043e9c8, STUDY to the directory containing this report, and PROFILE to audits/claude-2026-12-02/improvement-study/prof.py from 969d6aff8ecb84ecd3b9b616faf88ab5a4f75860. Choose a new output directory for each job. Running the following commands locally reproduces the measurements and the scalar summary.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p rerun
python "$STUDY/measure.py" "$PRODUCT" "$PROFILE" rerun/conductor-points-1 --cpus 1
python "$STUDY/measure.py" "$PRODUCT" "$PROFILE" rerun/conductor-points-4 --cpus 4
python "$STUDY/aggregate.py" rerun > combined.json
```
