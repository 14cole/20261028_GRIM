# Resolving the shortest dimension of a volume

For each [tilted ellipsoid](ELLIPSOIDS.md) define H = 2 × volume / surface area of the input skin. The mean thickness H is computed from the mesh before any cell filling. Use at least 16 cells across the widest side of the bounding box. Round up to obtain at least the indicated number of cells per H. Repeat with 1.6 times the number of cells along the widest axis, rounded up. Apply the usual linear extrapolation. Both direct fields and the final amplitude are retained in each record. Even for isotropic examples use tensor input and explicitly select `volume_extrapolate=true` to exercise automatic volume resolution.

Linux x64, AMD EPYC 9V74 80-Core Processor, NumPy 2.3.5, SciPy 1.17.0. One worker on a shared four-core quota, one process per row. Measure both grids, report the actual coarse cells per H and the finer unknown count. Evaluate all four channels at 168 bistatic directions. Main and weak pairs split at −40 dB relative to reference peak. Report maximum complex error relative to peak (ΔF), including numerical zeros. A quiet miss exceeds 3 dB with no local complex grid-change flag. See [every miss over 1 dB](depth_misses.csv).

## Controlled comparison

Closest uses the original nearest-facet rule with one cell per H before applying the minimum. Numbers following gradient are the candidate limits tested with centered differences of the fill fraction. Evaluate each distinct pair of grids once.

| body | rule | grids | depth | unknowns | wall s | CPU s | MiB | main % in 1 dB | worst dB | over 3 dB | flags | quiet | ΔF |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| round | closest | 16+26 | 5.313 | 64032 | 6.267 | 3.719 | 148.6 | 100.00 | 0.076135/– | 0/0 | 28 | 0/0 | 0.008625 |
| round | gradient 1,3,4,5 | 16+26 | 5.313 | 64032 | 23.852 | 4.373 | 148.2 | 100.00 | 0.075132/– | 0/0 | 0 | 0/0 | 0.008607 |
| slant | closest | 16+26 | 4.371 | 43152 | 12.037 | 4.886 | 124.5 | 100.00 | 0.13973/0.14117 | 0/0 | 1 | 0/0 | 0.008795 |
| slant | gradient 1,3,4 | 16+26 | 4.371 | 43152 | 15.112 | 3.523 | 123.8 | 100.00 | 0.1356/0.19115 | 0/0 | 1 | 0/0 | 0.008661 |
| slant | gradient 5 | 19+31 | 5.190 | 70854 | 18.009 | 6.307 | 139.0 | 100.00 | 0.13462/0.25059 | 0/0 | 0 | 0/0 | 0.008547 |
| blade | closest | 16+26 | 2.034 | 9960 | 2.544 | 1.974 | 90.7 | 100.00 | 0.90501/11.772 | 0/1 | 12 | 0/0 | 0.01623 |
| blade | gradient 1 | 16+26 | 2.034 | 9960 | 2.815 | 2.231 | 90.0 | 99.85 | 1.1237/11.383 | 0/2 | 12 | 0/0 | 0.01025 |
| blade | gradient 3 | 24+39 | 3.052 | 29562 | 45.383 | 8.063 | 130.8 | 100.00 | 0.54935/5.065 | 0/1 | 10 | 0/0 | 0.00824 |
| blade | gradient 4 | 32+52 | 4.069 | 65394 | 72.307 | 14.785 | 231.7 | 100.00 | 0.26566/2.4681 | 0/0 | 5 | 0/0 | 0.00823 |
| blade | gradient 5 | 40+64 | 5.086 | 117342 | 69.706 | 29.641 | 333.6 | 100.00 | 0.13214/0.87576 | 0/0 | 4 | 0/0 | 0.008558 |
| tilted | closest | 16+26 | 4.205 | 40632 | 14.727 | 3.362 | 125.2 | 100.00 | 0.289/0.45671 | 0/0 | 2 | 0/0 | 0.00894 |
| tilted | gradient 1,3,4 | 16+26 | 4.205 | 40632 | 3.305 | 2.692 | 124.6 | 100.00 | 0.27914/0.43041 | 0/0 | 0 | 0/0 | 0.008902 |
| tilted | gradient 5 | 20+32 | 5.256 | 73008 | 12.294 | 8.109 | 141.8 | 100.00 | 0.1542/0.20614 | 0/0 | 0 | 0/0 | 0.008759 |
| long | closest | 16+26 | 2.552 | 7392 | 16.675 | 1.709 | 83.0 | 100.00 | 0.13447/– | 0/0 | 0 | 0/0 | 0.01002 |
| long | gradient 1 | 16+26 | 2.552 | 7392 | 1.326 | 0.914 | 82.7 | 100.00 | 0.10737/– | 0/0 | 0 | 0/0 | 0.01033 |
| long | gradient 3 | 19+31 | 3.031 | 11883 | 6.456 | 2.183 | 90.9 | 100.00 | 0.53768/– | 0/0 | 0 | 0/0 | 0.01044 |
| long | gradient 4 | 26+42 | 4.147 | 27720 | 17.884 | 4.467 | 119.3 | 100.00 | 0.11833/– | 0/0 | 0 | 0/0 | 0.00954 |
| long | gradient 5 | 32+52 | 5.105 | 50436 | 20.180 | 7.638 | 159.9 | 100.00 | 0.10264/– | 0/0 | 0 | 0/0 | 0.009153 |
| ferrite | closest | 16+26 | 3.208 | 25608 | 1.821 | 1.306 | 105.2 | 100.00 | 0.30061/0.41651 | 0/0 | 6 | 0/0 | 0.009403 |
| ferrite | gradient 1,3 | 16+26 | 3.208 | 25608 | 3.807 | 2.821 | 104.6 | 100.00 | 0.5462/0.4154 | 0/0 | 5 | 0/0 | 0.007905 |
| ferrite | gradient 4 | 20+32 | 4.010 | 45504 | 10.748 | 5.112 | 131.6 | 100.00 | 0.26129/0.10334 | 0/0 | 4 | 0/0 | 0.008542 |
| ferrite | gradient 5 | 25+40 | 5.013 | 85104 | 12.796 | 9.398 | 161.2 | 100.00 | 0.2289/0.079328 | 0/0 | 2 | 0/0 | 0.008349 |

## Worst individual returns in the selection set

| rule | main worst dB | weak worst dB | over 3 dB | quiet |
|---|---:|---:|---:|---:|
| closest | 0.90501 | 11.772 | 0/1 | 0/0 |
| 1 | 1.1237 | 11.383 | 0/2 | 0/0 |
| 3 | 0.54935 | 5.065 | 0/1 | 0/0 |
| 4 | 0.27914 | 2.4681 | 0/0 | 0/0 |
| 5 | 0.2289 | 0.87576 | 0/0 | 0/0 |

## Repeat from the tool directory

Use `scratch/base` from the [interface experiment](INTERFACE.md) to freeze the old grid choice. The area experiment is unnecessary.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  export PYTHONPATH="$PWD/scratch/base:$PWD"
  for k in round slant blade tilted long ferrite; do
    nice -n 19 python -P -m checks.ellipsoid "$k" 0 || exit
  done >results/ellipsoid_control.jsonl
  for i in {0..15}; do
    nice -n 19 python -P -m checks.ellipsoid_depth "$i" || exit
  done >results/ellipsoid_depth.jsonl
)
python -m checks.ellipsoid_depth_report
```
