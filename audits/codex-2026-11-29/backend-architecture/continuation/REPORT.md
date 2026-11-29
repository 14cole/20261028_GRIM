# Can one frequency's Dense LU solve neighboring frequencies?

**Keep fresh Dense LU for this workload.** On a fixed asymmetric lossy dielectric with 181 incident directions, reusing the 4 GHz LU saved a factorization for a 4 kHz step. The two additional correction sweeps cost more than the saved factorization. For four target frequencies plus the anchor, two fresh processes per method gave 11.23 s median for fresh LU and 14.27 s for guarded reuse (+27%). The retained factors increased median process peak by 38.2 MiB. A separate production Dense run passed the solver's quality gate at every frequency.

## Experiment

The input is the supplied clockwise, curved, asymmetric 288-edge boundary in metres. It has one dielectric with relative permittivity 3.1 − 0.4i and permeability 1.6 − 0.2i. Its specified P1 mesh has 576 boundary panels and 1,152 complex current coefficients per polarization. Node coordinates and connectivity had one SHA-256 across all frequencies, processes and polarizations. Each target used −90° through +90° in 1° increments, both polarizations, with a single 181-column block. Each process started with empty state.

The two experimental arms call the main GHOST monostatic solver and replace only its Dense factor object. Both preserve the original mesh pipeline, full physical assembly of the target operator, co-polarization assembly sharing, target plane-wave loads and far-field projection. Fresh LU copies the physical matrix to Fortran-ordered complex double storage, factors it with SciPy's pivoted LAPACK LU, solves all columns, and applies the original operator to verify every column. The anchor arm keeps the 4 GHz LU for each polarization only for this job. Given target matrix A and incident loads B, it starts with X = LU_anchor⁻¹ B and corrects X with LU_anchor⁻¹(B − A X). The notation denotes triangular solves. It never forms an explicit inverse.

Every column needed both ‖b−Ax‖₂/‖b‖₂ ≤ 1e−11 and ‖b−Ax‖∞/(‖A‖∞ ‖x‖∞+‖b‖∞) ≤ 3e−14. We limited the work to four corrections and stopped early if the worst relative residual failed to fall by 20% or became nonfinite. Failure triggers a fresh direct target solve and both tests again. The original anchor stayed fixed across all four targets, so the reported offset always refers to 4 GHz. A converged or refactored target never replaced the anchor.

The matched trials disabled RHS compression, condition estimation and the production quality gate so both methods perform the same original-equation checks. A fifth, independent run used GHOST's actual production Dense factor, shipping equilibration, condition estimation and strict quality checks on exactly the same specified mesh and full RHS block. It also kept RHS compression off. Its wall clock for the five frequencies was 12.48 s. This is a numerical reference, not one of the matched performance replicates. The experiment does not implement release-level conditioning or equilibrated backward-error checks for anchor-derived solutions. A strict production implementation would need current-target evidence for those checks. We did not test Automatic mesh convergence.

## Timings

Seconds are medians of two fresh processes per experimental arm, run in direct, anchor, anchor, direct order. Linear work totals LU setup, triangular solves and original-equation checking for both polarizations. A “correction” in the table is per polarization, after its first triangular sweep. Total solve includes assembly, factors, both current solutions and projection. Imports, writing evidence and the comparison pass are outside the clock. Whole-job wall times include geometry parsing and all five public solves.

| GHz | Step | Outcome for both polarizations | Fresh linear | Anchor linear | Fresh full target | Anchor full target |
|---:|---:|---|---:|---:|---:|---:|
| 4 | 0 | Initial direct solve in both arms | 0.481 | 0.425 | 2.595 | 2.476 |
| 4.000004 | +0.0001% | 2 corrections, accepted | 0.420 | 0.609 | 2.139 | 2.293 |
| 4.004 | +0.1% | 4 corrections, direct fallback | 0.437 | 1.513 | 2.046 | 3.216 |
| 4.04 | +1% | 4 corrections, direct fallback | 0.464 | 1.591 | 2.170 | 3.546 |
| 4.8 | +20% | 1 correction increased residual, direct fallback | 0.447 | 0.844 | 2.278 | 2.738 |

At +4 kHz fresh LU for both polarizations took 0.203 s, triangular solves 0.111 s, checks 0.107 s. Reuse took 0.302 s in triangular solves and 0.307 s in checks. GHOST still assembled the full new-frequency matrix in both arms (1.597 and 1.564 s). At +4 MHz the residual continued to contract, reaching 1.48e−10 and 1.59e−10 after four corrections. A higher iteration ceiling might converge but this attempt alone had already cost more than fresh LU. At +800 MHz the first worst residual exceeded 1 in both systems and grew to about 2.

| Run | Wall, s | Process CPU, s | Peak RSS, MiB |
|---|---:|---:|---:|
| Fresh 1 | 10.92 | 10.90 | 149.0 |
| Anchor 1 | 14.83 | 14.82 | 187.5 |
| Anchor 2 | 13.71 | 13.67 | 184.5 |
| Fresh 2 | 11.53 | 11.51 | 146.7 |
| Production reference | 12.48 | 12.45 | 146.1 |

Both retained complex-double factors plus both 32-bit pivot arrays occupied exactly 40.51 MiB. Keeping two such factors scales as 32N²+8N bytes at N unknowns per polarization. At 32,768 unknowns the factors alone are 32 GiB plus pivot arrays, before current-target coefficients, right-hand sides or other state. The experimental implementation preserves the target matrix in RAM for independent residuals and copies on factorization. The release Dense driver has additional matrix-ownership and storage policies. This process RSS result should therefore be used for the measured implementation and size only. Processing the entire frequency band one polarization at a time could halve the retained factor cost but would require revisiting GHOST's current paired-polarization assembly sharing.

## Accuracy and implications

We compared every full complex field and the entire TE and TM current vector for every incident angle, including fallback results. Against the independently gated production reference, the largest pointwise complex field difference divided by that polarization/frequency's peak field was 3.15e−13 for either experimental arm. With each angle's own field as denominator, the maximum was 1.13e−12. The maximum per-angle relative current-vector 2-norm difference was 2.04e−12 for the anchor arm and 2.21e−12 for experimental fresh LU. The experimental arms compared directly differed by at most 1.86e−13 of peak field and 2.21e−12 in a current column. Each arm's two runs were bit-identical in all field and current comparisons. The geometric discretization was held fixed, so this tests the algebraic solve, not physical error against an independent continuum solution.

This closes the simple all-angle stationary-correction route as a release change on this case. All future targets still need physical assembly for a full target-operator check. Many incident directions make each additional triangular solve and original-operator multiply expensive. A larger N can shift the arithmetic balance because factorization costs O(N³) while block correction costs O(N² times the number of directions), but retaining the previous factors grows quadratically in memory. A future study would need to show a win at a realistic size and step after including target assembly, target-specific validation, a competitive direct RHS-compression policy, and memory for the anchors. Other acceleration methods, changes of mesh or material, near-singular systems, one/few-angle jobs, dynamic re-anchoring, and other geometries were outside this test.

## Reproduction and data

Production tree is main at `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. AMD EPYC 7763 Linux x86-64, one process pinned to CPU 0, one BLAS/assembly thread, NumPy 2.3.5, SciPy 1.17.0, OpenBLAS 0.3.30. The container limit was 16 GiB. One host, two replicates per experimental arm, one independently gated reference. Applications should not read repeatability on these arrays as universal performance or accuracy.

From a clean copy of this directory, supply a separate empty output location. The scratch path is write-only during the solves and used for comparing full currents afterwards. No previous job's field, current or factor is consumed by another solve.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for r in direct1 anchor1 anchor2 direct2 production; do
  taskset -c 0 python run.py /path/to/main "rerun/$r" "${r%[12]}" "/tmp/lu-study-$r" || exit 1
done
cp analyze.py rerun/
(cd rerun && taskset -c 0 python analyze.py /tmp/lu-study-)
```

Each run directory includes every returned complex far field, per-angle original relative residuals, raw stage/whole timings and peak RSS. The matched experiment also includes per-angle backward errors and the worst original residual at every iteration. `summary.json` and `all_column_comparisons.npz` give direct-versus-anchor, replicate-versus-replicate, and public-production comparisons. The scripts regenerate full current arrays under the chosen scratch prefix.
