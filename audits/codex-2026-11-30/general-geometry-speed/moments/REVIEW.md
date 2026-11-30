# Analytic illumination and observation integrals on arbitrary straight panels

The existing GHOST first-order (P1) path already uses analytic straight-element moments. Its quadratic and cubic paths integrate a plane wave times a polynomial basis with a Gauss rule. This experiment replaced only that higher-order integral inside the regular solver with a compiled CPU implementation, on a single run with the original geometry, directions, mesh and numerical checks. The new implementation removed about 0.10–0.15 s of integrated function time per eligible job here. That saving was too small to resolve consistently in the time from starting Python to finishing the angular field export.

## Mathematics and validation

Write each panel basis function as a sum of Legendre polynomials on the interval from −1 to +1. If the panel edge is e, the direction is d and the real exterior wavenumber is k, set u = k(e·d)/2. The integral of the nth Legendre polynomial times exp(i u x), divided by two, is iⁿ times the real spherical Bessel function jₙ(u). Multiplying by element length and the phase at its midpoint gives the moments for each test function. A series near zero avoids cancellation in the recurrence. The existing limit on exceptionally long elements and the shipping angle handling remain in force. No step assumes a shape or exploits symmetry.

Independent 350-node quadrature with barycentric polynomial interpolation gave a worst normalized discrepancy of **1.11e−14** on zero, negative, threshold and near-maximum supported spans. Comparisons to the shipping integral were within 9.37e−15. All forty full jobs passed their numerical gates. The largest complex field difference over both polarizations and all requested angles was 8.18e−14 of the channel peak. Held and the 8 GHz Automatic dielectric jobs used the existing P1 path and were bit-identical. [Validation grid and comparison](validate.py) · [Moment discrepancies](validation.json)

## Measured time in seconds

Four fresh jobs per setting and case, interleaved original/trial/trial/original, repeated twice. Original and trial include the same lightweight clock around the replaced routine. The outer clock runs through the normal field export to GRIM. One numerical thread per process, with other studies active on independently pinned CPUs. The table gives medians. Whole-job minimum/maximum ranges overlap in all five comparisons. These results include real interpreter startup, parsing, material preparation, solving, field checks and writing the complete complex field. The fixed P3 control enforces strict algebraic checks without running Automatic mesh search.

| Input and workflow | Angles | Largest system | Original → trial integral | Original → trial whole job |
|---|---:|---:|---:|---:|
| Connected coated body, four junctions, 4.3476 GHz Automatic, P1 | 360 | 825 | 0 → 0 | 5.70 → 5.67 |
| Irregular homogeneous dielectric, 8 GHz Automatic, P1 | 360 | 1,296 | 0 → 0 | 5.54 → 5.57 |
| Same dielectric, 15 GHz Automatic, P3 accepted | 360 | 714 | 0.124 → 0.023 | 3.99 → 3.35 |
| Same dielectric, 8 GHz fixed P3 control | 360 | 2,592 | 0.170 → 0.025 | 7.81 → 7.89 |
| Connected cambered mixed-material outline, 2 GHz Automatic, P3 accepted | 180 | 2,956 | 0.138 → 0.019 | 17.55 → 18.78 |

On the 15 GHz dielectric, the median measured component saving was 0.10 s, and the baseline portion was only 0.124 s. The 0.64 s difference in median whole-job time cannot be assigned to this integral. The 8 GHz and 15 GHz Automatic meshes choose different polynomial orders, so these rows should not be used to predict solve time versus frequency. Keep the optimization as a possible minor improvement only if a future workload is dominated by this operation. [Per-run costs and errors](summary.json)

## Reproduction

From a clean extraction set GRIM_ROOT to the exact production checkout. To run fresh jobs in a directory with existing results, move results aside first and create a new results directory. To rescore without rerunning jobs just run score.py. The dielectric input was derived from the earlier asymmetric dielectric fixture with 20 requested points per wavelength. The literal file included here is the one actually solved.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
gcc -O3 -std=c11 -fPIC -shared -ffp-contract=off -Wall -Wextra moments.c -o libmoments.so -lm
python validate.py "$GRIM_ROOT"
taskset -c "$BENCH_CPU" python sweep.py "$GRIM_ROOT" held dielectric poly cambered diel15
python score.py
```

The raw .grim files and worker receipts are in the evidence archive. The native candidate library is rebuilt from moments.c. Windows and a physical 32 GB desktop were outside this study.
