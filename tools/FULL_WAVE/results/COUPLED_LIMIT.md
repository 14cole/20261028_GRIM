# Charge and curl cancellation at low frequency

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. Run one low-priority thread concurrently with other work. Inject a unit plane wave and compare both polarizations over the [same bistatic grid](LONG_WAVE.md) to a spherical wave expansion. Use radius 0.1 m, εᵣ = (2.25-0.08j), μᵣ = (1.18-0.035j). The air wave number times radius is x. The two discrete spheres are subdivisions of an icosahedron. At fixed x and grid, only the algebra and assembly change. The public mesher and material dispatcher are bypassed. This recovers failure modes that the public solver prevents.

Wall and process CPU seconds cover the matrix construction, direct solve and field, ending before error evaluation. One process per mesh size. Peak resident memory includes all previous cases on that mesh. The reciprocal condition estimate uses the matrix one-norm and the LU factor. Residual is the largest relative column norm in the tested system, before any current transformation is undone.

## Formulations

* Ordinary assembles the two-current system with inverse frequency coefficients, exciting and testing with ordinary exponential waves.
* Charge constructs a loop and a tree basis for each current. It uses two balanced coefficient choices with the same Green function to isolate the scalar potential. Apply the transformed excitation and radiation tests before dividing by the small electrical length. Leave the full curl integral in the loop-loop block.
* Drop sets the entire cross coupling between electric and magnetic loops to zero. This deliberately loses the dynamic contribution.
* Static subtracts the zero-frequency curl quadrature from the physical one in the loop-loop block only.
* Rescale evaluates that difference at k₀D = 1e−4 when k₀D is smaller and scales by the square of the frequency ratio. D is the largest side of the bounding box. This is a leading-term approximation.

In all transformed trials, average the two cross blocks with transpose symmetry before projection. Curl is the maximum absolute loop-loop cross entry after division by k₀h, with h the square root of mean twice-area. It should tend to zero linearly with x. Do not generalize static subtraction to harmonic currents around a handle.

Score all 644 nonzero samples per job. All fall within 40 dB of the peak. The remaining 28 samples are below 1e−12 of the peak in the reference. At these zeros report maximum absolute leakage relative to peak. ΔF is maximum complex difference relative to peak across every sample, including zeros. [Changes over 1 dB](dual_misses.csv) give individual angles and errors in meters.

## 240 current coefficients

| x | Method | Wall s | CPU s | MiB | 1/κ | Residual | Curl | ≤1 dB | >3 dB | Worst dB | ΔF | Leakage |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | ordinary | 2.185 | 0.487 | 75.3 | 0.0003472 | 3.664e-15 | – | 0.000% | 0 | 1.187 | 0.1274 | 1.853e-08 |
| 0.2 | charge | 10.941 | 2.192 | 75.3 | 7.113e-05 | 1.518e-15 | 0.0002398 | 0.000% | 0 | 1.187 | 0.1274 | 1.854e-08 |
| 0.2 | drop | 5.772 | 1.957 | 75.3 | 7.113e-05 | 1.315e-15 | 0 | 0.000% | 0 | 1.1871 | 0.1274 | 1.068e-06 |
| 0.2 | static | 6.878 | 1.884 | 75.3 | 7.113e-05 | 1.367e-15 | 0.0002397 | 0.000% | 0 | 1.187 | 0.1274 | 2.838e-07 |
| 0.2 | rescale | 6.136 | 2.214 | 75.3 | 7.113e-05 | 1.367e-15 | 0.0002397 | 0.000% | 0 | 1.187 | 0.1274 | 2.838e-07 |
| 2e-08 | ordinary | 3.454 | 0.710 | 73.1 | 9.511e-20 | 3.267e-06 | – | 0.155% | 638 | 69.108 | 39.322 | 38.01 |
| 2e-08 | charge | 7.440 | 1.863 | 75.2 | 4.452e-07 | 2.11e-13 | 1323 | 0.000% | 0 | 1.1751 | 0.12651 | 9.637e-09 |
| 2e-08 | drop | 8.444 | 1.848 | 75.2 | 7.55e-05 | 1.542e-15 | 0 | 0.000% | 0 | 1.1751 | 0.12651 | 4.347e-11 |
| 2e-08 | static | 3.519 | 2.132 | 75.3 | 7.55e-05 | 1.472e-15 | 6.92e-09 | 0.000% | 0 | 1.1751 | 0.12651 | 1.495e-10 |
| 2e-08 | rescale | 9.439 | 3.612 | 75.3 | 7.55e-05 | 1.507e-15 | 2.363e-11 | 0.000% | 0 | 1.1751 | 0.12651 | 4.347e-11 |

## 960 current coefficients

| x | Method | Wall s | CPU s | MiB | 1/κ | Residual | Curl | ≤1 dB | >3 dB | Worst dB | ΔF | Leakage |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | ordinary | 9.287 | 3.377 | 111.5 | 8.617e-05 | 8.519e-15 | – | 100.000% | 0 | 0.30237 | 0.03409 | 4.971e-09 |
| 0.2 | charge | 16.857 | 9.194 | 137.7 | 3.387e-06 | 2.027e-15 | 0.000554 | 100.000% | 0 | 0.30237 | 0.03409 | 4.971e-09 |
| 0.2 | drop | 25.922 | 10.816 | 137.7 | 3.387e-06 | 2.169e-15 | 0 | 100.000% | 0 | 0.30498 | 0.034083 | 6.663e-06 |
| 0.2 | static | 30.838 | 13.088 | 138.6 | 3.387e-06 | 2.322e-15 | 0.0005521 | 100.000% | 0 | 0.30245 | 0.03409 | 1.018e-06 |
| 0.2 | rescale | 35.351 | 13.123 | 138.7 | 3.387e-06 | 2.322e-15 | 0.0005521 | 100.000% | 0 | 0.30245 | 0.03409 | 1.018e-06 |
| 0.002 | ordinary | 48.399 | 4.276 | 138.8 | 8.598e-09 | 3.753e-12 | – | 100.000% | 0 | 0.29902 | 0.033834 | 1.852e-10 |
| 0.002 | charge | 19.857 | 9.088 | 138.7 | 3.507e-06 | 1.583e-15 | 0.02415 | 100.000% | 0 | 0.29904 | 0.033837 | 1.136e-13 |
| 0.002 | drop | 22.499 | 10.102 | 138.7 | 3.513e-06 | 1.408e-15 | 0 | 100.000% | 0 | 0.29903 | 0.033835 | 1.352e-07 |
| 0.002 | static | 39.363 | 12.987 | 138.8 | 3.513e-06 | 1.512e-15 | 5.388e-06 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 0.002 | rescale | 79.717 | 13.349 | 138.8 | 3.513e-06 | 1.512e-15 | 5.388e-06 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-06 | ordinary | 2.904 | 2.576 | 139.8 | 3.41e-16 | 5.874e-09 | – | 34.006% | 112 | 11.451 | 0.21031 | 0.001746 |
| 2e-06 | charge | 13.873 | 10.834 | 139.8 | 1.22e-06 | 1.584e-14 | 24.15 | 98.602% | 0 | 1.743 | 0.024244 | 1.143e-10 |
| 2e-06 | drop | 68.654 | 11.756 | 138.8 | 3.513e-06 | 1.338e-15 | 0 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-06 | static | 74.084 | 13.235 | 138.8 | 3.513e-06 | 1.432e-15 | 5.622e-09 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-06 | rescale | 56.171 | 18.503 | 139.8 | 3.513e-06 | 1.641e-15 | 5.388e-09 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-08 | ordinary | 12.733 | 3.244 | 139.8 | 1.216e-20 | 3.065e-06 | – | 1.087% | 623 | 56.919 | 8.9149 | 8.915 |
| 2e-08 | charge | 35.937 | 9.600 | 139.8 | 2.095e-08 | 6.7e-13 | 2415 | 98.602% | 0 | 1.7181 | 0.024218 | 1.065e-08 |
| 2e-08 | drop | 13.777 | 8.570 | 139.8 | 3.513e-06 | 1.328e-15 | 0 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-08 | static | 36.799 | 11.832 | 139.8 | 3.513e-06 | 1.716e-15 | 1.107e-08 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-08 | rescale | 56.773 | 16.362 | 139.8 | 3.513e-06 | 1.24e-15 | 5.388e-11 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-10 | ordinary | 20.133 | 3.984 | 140.0 | 9.349e-21 | 5.534e-08 | – | 2.019% | 594 | 32.751 | 2.3909 | 0.0009509 |
| 2e-10 | charge | 52.893 | 10.729 | 140.0 | 2.107e-10 | 8.473e-11 | 2.415e+05 | 98.602% | 0 | 1.7183 | 0.024218 | 1.08e-06 |
| 2e-10 | drop | 25.648 | 10.107 | 140.0 | 3.513e-06 | 1.514e-15 | 0 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |
| 2e-10 | static | 66.840 | 13.339 | 140.0 | 3.513e-06 | 1.752e-15 | 1.289e-06 | 100.000% | 0 | 0.29903 | 0.033835 | 1.349e-07 |
| 2e-10 | rescale | 101.100 | 15.132 | 140.0 | 3.513e-06 | 1.547e-15 | 5.388e-13 | 100.000% | 0 | 0.29903 | 0.033835 | 1.347e-07 |

## Interpreting the curl

Compare the magnitude of that cross block as the size decreases. A small residual in the charge experiment can coexist with a large spurious static contribution. Direct static subtraction still combines rounded integrals before dividing by electrical length. This motivates evaluating the dynamic remainder inside the kernel, using the physical wave number even in the smallest cases.

## Repeat from tools/FULL_WAVE

The report alone needs only the JSON lines and the check sources. For the historical integrations use the library from `1a37856`.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.dual_trial 1 --scales 2e-08 0.2 || exit
  nice -n 19 python -m checks.dual_trial 2 --scales 0.2 0.002 2e-06 2e-08 2e-10 || exit
) >results/dual_trial.jsonl
python -m checks.dual_report
~~~
