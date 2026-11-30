# Shared source bases on arbitrary mixed-material geometry

**There is reusable numerical structure in three dissimilar geometries.** Sharing a basis for each source cluster cut the numeric storage of the low-rank far blocks by **29–50%** at a per-block relative Frobenius discrepancy below 1e−12. On a single CPU thread, applying these far blocks to 180 simultaneous complex vectors achieved **1.47–2.17× the throughput** of the current packed block-row calculation. These are measured far-block results. On the profiled airfoil all complete operator products together took 0.266 s, while constructing the operator took 9.70 s. To improve the complete solver substantially, the shared bases would have to save original coefficient evaluations or reduce factorization work.

## What GHOST already shares

The shipping H-matrix already collects the separated partners of one receiving cluster into one factorization U times V. There is exactly one such left factor for each low-rank receiving cluster in these captures. A source cluster can still be seen from several different receiving clusters. For each such source interval I grouped the corresponding slices of V, keeping the shipping U for every receiving cluster. These copies are numerical pieces of different interactions. Nothing requires duplicate geometry, reflection, rotation, or saving data from an earlier solve.

The pilot reads unscaled, complex128 factors immediately after normal shipping H-matrix construction and validation. Each original input then finishes its native solve with the ordinary factors and strict quality gate. The 2 GHz mixed airfoil, 4 GHz asymmetric lossy dielectric and two unequal off-centre coated conductors at 10 GHz all selected the H-matrix backend. Both polarization operators were inspected. The first and third fixtures used 180 monostatic views and the second used 360.

For each source interval, normalize each physical subblock by its own Frobenius norm. Economy QR of its original U supplies R, so working with R times the matching V slice gives the exact same right singular subspace and Frobenius norm as the physical block, up to roundoff. Stack those normalized products vertically and use a singular value decomposition to find the shared right basis. Choose the smallest dimension whose worst subblock projection error meets 95% of the tolerance; then explicitly reconstruct **every** subblock from the original U, coupling and shared right basis to verify the tolerance. If the basis and all its per-receiver couplings cost more than the original V slices, retain the original representation. Control calculations allow each V slice to recompress individually. No cross-level nested transfer or shared basis across polarizations is assumed.

## How much structure was shared?

All numbers below use a maximum 1e−12 relative Frobenius discrepancy per changed block. The ranks compare the joint dimension summed over source groups with at least two receiver lists against the sum of ranks when those same interactions are treated separately. The two numbers in each storage column give the two polarization operators. The stored-operator reduction is the reduction in numeric arrays divided by the shipping operator's reported retained bytes. It excludes new indexing overhead, packing workspace, inverse storage and the rest of process RSS.

| Geometry, largest system | Source groups / shared by ≥2 receiver lists | Joint vs separate numerical ranks, first operator | Low-rank far-array reduction | Reduction relative to retained operator |
|---|---:|---:|---:|---:|
| Airfoil, 1,966 | 26 / 19 | 489 / 951 | 28.9%, 29.6% | 5.72%, 5.83% |
| Asymmetric dielectric, 3,072 | 24 / 24 | 728 / 1,651 | 50.4%, 50.2% | 13.09%, 12.92% |
| Two coated conductors, 4,416 | 54 / 38 | 1,284 / 2,349 | 47.9%, 48.6% | 8.02%, 8.12% |

The incremental benefit beyond separate spatial subblock recompression was 9.8–19.9% of original low-rank far-array bytes, depending on the operator. The largest individual block peak discrepancy (max entry difference divided by the original block's largest entry) was 6.35e−12. Frobenius and maximum-entry discrepancies have different denominators. The reports also give the results at 1e−8 and 1e−10. This is incremental error on top of the shipping H-matrix's own approximation; propagation into currents and observable fields through an ill-conditioned system remains untested. The larger coated example kept 26 other far receiver lists dense and its near array alone held 64.5 MiB per polarization. These bytes cannot benefit from the tested conversion.

## Speed of the far multiply

On the first operator of each input, the three comparison kernels multiply the same fixed, independently generated complex probes. This is one bank of 180 right-hand sides computed together. The baseline matches shipping's packed operation: gather the source rows for the receiving cluster, then perform V times the bank and U times that result. A second baseline splits the original V into pieces for contiguous source slices and sums the products. The shared version computes each eligible source projection once per bank, gathers projected rows, and applies prepacked couplings per receiver. All methods include gathering, allocation and accumulation and exclude the common permutation from physical to tree ordering, dense near terms and dense far fallback. Seven interleaved measurements of each method use three bank applications per measurement after warmup. Actual elapsed times below are medians.

| Geometry | Packed original | Piecewise original | Shared packed | One-time conversion plus block validation | Full-bank applications to recover conversion vs packed original |
|---|---:|---:|---:|---:|---:|
| Airfoil | 14.60 ms | 12.68 ms | 9.96 ms | 0.098 s | 22 |
| Asymmetric dielectric | 34.50 ms | 28.66 ms | 15.87 ms | 0.323 s | 18 |
| Two coated conductors | 58.16 ms | 52.62 ms | 30.53 ms | 0.643 s | 24 |

The largest whole-bank relative Frobenius discrepancy was 5.43e−13. The faster original piecewise control raises the break-even counts to 36, 26 and 30 banks. One incidence contributes one column, so a 180-angle sweep alone is not 180 bank applications. Each timed conversion recomputed the single-tolerance rank selection and validated each converted block. The conversion starts with the existing shipping factors already built and uses the original and replacement arrays simultaneously. It excludes loading raw factors and the multi-tolerance research scan. These timings supply no process-peak RAM claim.

In the independent unmodified 2 GHz stock-airfoil profile, the entire shipping HMatrixOperator.matmul took 0.266 s across 31 calls of different shapes. This includes both polarizations and all near terms. The 296 restricted range multiplications used in factorization took another 0.190 s; the prototype does not implement those operations. Hierarchical assembly took 9.70 s in the 12.38 s public solver. Thus post-build conversion for ordinary full-bank multiplication targets at most about 2.15% of this profiled solve time before paying the conversion. The totals are inclusive for each function and should not be combined as a forecast. A direct construction method would need a prospective demonstration of fewer original coefficient requests, robust per-source samples on unfamiliar mixed-material geometries, and unchanged full fields, quality/refusal outcomes and total time.

## Evidence and reproduction

The raw directory contains all arrays for both airfoil operators and the first operators of the dielectric and coated cases, covering every timed multiplication directly and occupying approximately 40.5 MiB when compressed. raw-index.json records every original factor array's SHA-256 as well as each original NPZ digest for all six operators. All six have complete cluster ranges, rank and per-group reconstruction results in results/. Omitted arrays can be regenerated using the same release solver with the two supplied geometry files. The archive includes the unmodified native fields for the three successful original solves.

Use the release Python requirements at GHOST main 394f782 and an allowed CPU. For a direct field-independent check without loading GHOST, run these commands in this directory using NumPy and SciPy:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 2 python analyze.py raw results/airfoil-0-manifest.json
taskset -c 2 python apply.py raw airfoil-0
```

To regenerate all six operators and reports from the physical inputs, run `BENCH_CPU=2 sh run.sh /path/to/394f782 /tmp/ghost-source-factors`. The actual tests used Linux, one CPU for each measured process and the distributed compiled libraries. Other work sometimes used other cores on this host. No Windows, physical 32 GB desktop, complex-symmetric factorization assumption or long-term stored solve is part of this experiment.
