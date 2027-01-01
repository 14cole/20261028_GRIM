# Selecting the subspace for a cheaper inverse

Linux x64 on AMD EPYC 9V74 80-Core Processor, four workers on a four-core quota. Use the [loaded rocket sector](TREES.md), 18,756 currents at 4 GHz, with the same 128 incident and receive columns and the same retained accurate operator. Write the original strips to packed scratch storage before timing. Allow 0.85 GB to keep decoded original blocks after factorization. Each solve includes full defect correction and the independent projected residual. Every row runs in a fresh process. Short lower-priority checks shared this host. Timing scatter between repetitions can exceed the differences between methods. Compare widths and factor bytes too.

On a compressed strip QV try to remove a relative Frobenius norm of at most half the inverse tolerance t from V. This is a cost rule. The columns of Q from successive batches need not be orthogonal. Check physical currents against the original operator separately. None of the methods shortens the residual product.

* Prefix takes leading rows of V. Order sorts them by decreasing energy.
* Full diagonalizes VVᴴ in double precision and rotates Q and V into the leading range. Leading and quarter first spend 4% and 25% of the squared budget on trimming the tail, then use only the remaining budget for the Hermitian eigenproblem.
* Sample uses the leading trim and trains the rotation on uniformly spaced columns. Check captured energy on all columns. In each rotation trial keep the ordinary prefix when it has no more rows. The rotated pieces occupy extra memory until used at their parent.

Factor includes selection and merging. Step counts applications of the inverse after the initial solve. Total and CPU are seconds for factor and solve. Peak MiB counts the full process, including input and the subsequent independent check against all original strips in complex double precision. Factor MB is the retained factor only. Compare reaction magnitudes to the original accurate factor, through and below the 40 dB floor. A reaction of one symmetry sector is only part of the final scattered field.

| t | Method | Rep | Width | Step | Setup s | Factor s | Solve s | Total s | CPU s | Peak MiB | Factor MB | Residual | Worst dB | Weak dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | prefix | 1 | 1,551 | 2 | 0.194 | 7.862 | 12.577 | 20.439 | 72.684 | 1186.6 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| 0.03 | order | 1 | 1,513 | 2 | 0.259 | 6.000 | 6.250 | 12.250 | 45.749 | 1187.2 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| 0.03 | full | 1 | 1,120 | 2 | 2.133 | 6.182 | 11.845 | 18.027 | 67.110 | 1186.5 | 270.22 | 1.61e-06 | 2.8344e-05 | 0.0018736 |
| 0.03 | leading | 1 | 1,122 | 2 | 0.400 | 4.655 | 5.040 | 9.695 | 36.064 | 1184.6 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| 0.03 | quarter | 1 | 1,147 | 2 | 0.600 | 4.554 | 6.368 | 10.922 | 40.297 | 1187.1 | 270.81 | 1.58e-06 | 3.4167e-05 | 0.0016119 |
| 0.03 | sample | 1 | 1,482 | 2 | 1.086 | 6.143 | 6.383 | 12.526 | 47.361 | 1196.1 | 279.44 | 1.49e-06 | 2.2459e-05 | 0.0023409 |
| 0.03 | sample | 2 | 1,482 | 2 | 0.639 | 4.419 | 7.300 | 11.719 | 43.758 | 1195.2 | 279.44 | 1.49e-06 | 2.2459e-05 | 0.0023409 |
| 0.03 | quarter | 2 | 1,147 | 2 | 1.048 | 5.653 | 5.010 | 10.663 | 39.050 | 1187.2 | 270.81 | 1.58e-06 | 3.4167e-05 | 0.0016119 |
| 0.03 | leading | 2 | 1,122 | 2 | 0.815 | 4.626 | 6.789 | 11.414 | 40.119 | 1185.0 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| 0.03 | full | 2 | 1,120 | 2 | 2.823 | 6.620 | 4.938 | 11.558 | 44.043 | 1190.3 | 270.22 | 1.61e-06 | 2.8344e-05 | 0.0018736 |
| 0.03 | order | 2 | 1,513 | 2 | 0.274 | 4.338 | 4.415 | 8.752 | 31.438 | 1189.8 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| 0.03 | prefix | 2 | 1,551 | 2 | 0.140 | 3.398 | 4.995 | 8.393 | 30.362 | 1187.4 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| 0.03 | leading | 3 | 1,122 | 2 | 0.416 | 3.296 | 5.871 | 9.167 | 34.239 | 1184.7 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| 0.03 | full | 3 | 1,120 | 2 | 3.353 | 7.303 | 5.671 | 12.974 | 47.895 | 1185.6 | 270.22 | 1.61e-06 | 2.8344e-05 | 0.0018736 |
| 0.03 | prefix | 3 | 1,551 | 2 | 0.159 | 9.865 | 7.421 | 17.287 | 62.600 | 1187.4 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| 0.03 | sample | 3 | 1,482 | 2 | 0.933 | 4.341 | 5.454 | 9.795 | 36.278 | 1194.7 | 279.44 | 1.49e-06 | 2.2459e-05 | 0.0023409 |
| 0.03 | quarter | 3 | 1,147 | 2 | 0.418 | 3.665 | 4.484 | 8.149 | 30.646 | 1185.1 | 270.81 | 1.58e-06 | 3.4167e-05 | 0.0016119 |
| 0.03 | order | 3 | 1,513 | 2 | 0.234 | 3.327 | 4.885 | 8.212 | 30.177 | 1187.9 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| 0.01 | prefix | 1 | 2,009 | 2 | 0.125 | 7.324 | 7.511 | 14.835 | 53.613 | 1211.0 | 305.99 | 3.02e-07 | 1.4779e-05 | 0.0018187 |
| 0.01 | order | 1 | 1,961 | 2 | 0.240 | 5.083 | 6.486 | 11.570 | 43.006 | 1212.8 | 305.03 | 3.04e-07 | 1.4898e-05 | 0.0020013 |
| 0.01 | full | 1 | 1,444 | 2 | 2.137 | 6.496 | 5.394 | 11.890 | 44.114 | 1207.9 | 293.73 | 3.17e-07 | 1.4031e-05 | 0.0015934 |
| 0.01 | leading | 1 | 1,447 | 2 | 0.624 | 5.299 | 5.810 | 11.109 | 41.017 | 1208.1 | 293.77 | 3.19e-07 | 1.4458e-05 | 0.0014921 |
| 0.01 | quarter | 1 | 1,467 | 2 | 1.789 | 7.489 | 5.528 | 13.017 | 46.868 | 1209.9 | 294.44 | 3.09e-07 | 1.5941e-05 | 0.0017845 |
| 0.01 | sample | 1 | 1,909 | 2 | 0.506 | 4.757 | 5.420 | 10.178 | 37.197 | 1221.1 | 305.65 | 3.03e-07 | 1.4277e-05 | 0.0017492 |

## Comparison with the prefix at the same inverse tolerance

Use medians for time and width, the maximum for errors and memory. Speed divides prefix time by method time. Current is the largest relative column difference from the retained current solution. See the [records](thinner.jsonl) for all reaction values, CPU times and residuals.

| t | Method | Trials | Width | Wall s | Speed | CPU s | CPU ratio | MiB | Current | Worst dB | Weak dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | prefix | 3 | 1,551 | 17.287 | 1.000× | 62.600 | 1.000× | 1187.4 | 4.82e-06 | 2.5831e-05 | 0.0011436 |
| 0.03 | order | 3 | 1,513 | 8.752 | 1.975× | 31.438 | 1.991× | 1189.8 | 4.83e-06 | 2.3632e-05 | 0.0013281 |
| 0.03 | full | 3 | 1,120 | 12.974 | 1.332× | 47.895 | 1.307× | 1190.3 | 5.57e-06 | 2.8344e-05 | 0.0018736 |
| 0.03 | leading | 3 | 1,122 | 9.695 | 1.783× | 36.064 | 1.736× | 1185.0 | 5.57e-06 | 2.656e-05 | 0.001685 |
| 0.03 | quarter | 3 | 1,147 | 10.663 | 1.621× | 39.050 | 1.603× | 1187.2 | 5.43e-06 | 3.4167e-05 | 0.0016119 |
| 0.03 | sample | 3 | 1,482 | 11.719 | 1.475× | 43.758 | 1.431× | 1196.1 | 4.89e-06 | 2.2459e-05 | 0.0023409 |
| 0.01 | prefix | 1 | 2,009 | 14.835 | 1.000× | 53.613 | 1.000× | 1211.0 | 3.67e-06 | 1.4779e-05 | 0.0018187 |
| 0.01 | order | 1 | 1,961 | 11.570 | 1.282× | 43.006 | 1.247× | 1212.8 | 3.69e-06 | 1.4898e-05 | 0.0020013 |
| 0.01 | full | 1 | 1,444 | 11.890 | 1.248× | 44.114 | 1.215× | 1207.9 | 3.71e-06 | 1.4031e-05 | 0.0015934 |
| 0.01 | leading | 1 | 1,447 | 11.109 | 1.335× | 41.017 | 1.307× | 1208.1 | 3.73e-06 | 1.4458e-05 | 0.0014921 |
| 0.01 | quarter | 1 | 1,467 | 13.017 | 1.140× | 46.868 | 1.144× | 1209.9 | 3.71e-06 | 1.5941e-05 | 0.0017845 |
| 0.01 | sample | 1 | 1,909 | 10.178 | 1.458× | 37.197 | 1.441× | 1221.1 | 3.67e-06 | 1.4277e-05 | 0.0017492 |

## Repeat from tools/FULL_WAVE

Use the last line for offline rescoring.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
mkdir -p scratch
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800
(
  python -m checks.thinner prefix --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner order --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner full --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner leading --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner quarter --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner sample --tolerance 0.03 --trial 1 || exit
  python -m checks.thinner sample --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner quarter --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner leading --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner full --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner order --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner prefix --tolerance 0.03 --trial 2 || exit
  python -m checks.thinner leading --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner full --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner prefix --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner sample --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner quarter --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner order --tolerance 0.03 --trial 3 || exit
  python -m checks.thinner prefix --tolerance 0.01 --trial 1 || exit
  python -m checks.thinner order --tolerance 0.01 --trial 1 || exit
  python -m checks.thinner full --tolerance 0.01 --trial 1 || exit
  python -m checks.thinner leading --tolerance 0.01 --trial 1 || exit
  python -m checks.thinner quarter --tolerance 0.01 --trial 1 || exit
  python -m checks.thinner sample --tolerance 0.01 --trial 1 || exit
) >results/thinner.jsonl
python -m checks.thinner_report
~~~
