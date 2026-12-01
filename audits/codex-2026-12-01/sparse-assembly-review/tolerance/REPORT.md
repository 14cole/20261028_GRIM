# Does changing the list tolerance make an unseen mixed-body job faster?

The drawing has a reentrant lossy magnetic dielectric, a detached asymmetric PEC plate and a second polygon with a different material. Its full extent is 120 mm. The frequency is 7.3 GHz. The field metric is the maximum absolute complex difference over 180 monostatic azimuths, divided by the comparison channel's own peak, separately for TE and TM. The main fixed P1 job has 891 panels, 1,543 unknowns per polarization and eight compressible far lists per polarization. It exercises the real regional assembly, Linux native library, paired operator, inverse and public solver. [Literal geometry](offset-48.geo) · [Prospective plan and departures](PLAN.md)

## Which tolerance is changing?

GHOST's far-list tolerance of 1e-12 sets the scaled Frobenius target of the adaptive cross approximation. There are then two different checks. After assembly the measured row errors on independently evaluated sample rows, in both physical and scaled units, must meet the 1e-11 release limit. After the inverse and solve, each solution must satisfy its exact sampled-row backward-error limit, normally 1e-12. If the second check fails, shipping rebuilds the operator at a tenth of its current tolerance and retries. Other linear quality checks, condition checks and the Automatic change policy remain active throughout.

The study changes the default HMatrix constructor argument for the initial build; the normal retry still chooses its own tolerance. With the release 1e-11 operator gate, candidate operators can be discarded for the tile operator within the same job. An experimental arm also sets the row gate to ten times the candidate list tolerance. It leaves the independent solve check at its shipping setting. Tightening every far coefficient against an arbitrary field-error target would conflate three different quantities.

## What changed in a complete public solve?

**Keep the shipping list tolerance.** Relaxing it from 1e-12 to 3e-12 while retaining all gates reduced the number of coefficients requested by just 0.17%. Moving to 1e-11 increased coefficient requests by 0.34% and let a real localized error exceed the shipping sampled-row threshold on one unsampled row of one list. Neither variant showed a 20% complete-job time improvement.

| Fixed P1 list / sampled-operator gate | Clean launch-to-export wall, s | Peak MiB | Result on both channels |
|---|---:|---:|---|
| 1e-12 / 1e-11, shipping | 9.91 median, 6.14–12.98 | 202 | Hierarchical, one paired construction |
| 3e-12 / 1e-11 | 11.42 median | 203 | Hierarchical, one paired construction |
| 1e-11 / 1e-11 | 11.37 median | 203 | Hierarchical, one paired construction. One unsampled far-list row over the operator threshold |
| 1e-10 / 1e-11 | 23.72, one run | 178 | Initial hierarchical operator rejected; shipping tile path published |
| 1e-8 / 1e-11 | 18.29, one run | 178 | Initial hierarchical operator rejected; shipping tile path published |
| 1e-10 / 1e-9 | 16.07 median | 201 | One polarization rebuilt at 1e-11. Published |
| 1e-8 / 1e-7 | 15.77 median | 198 | Exact-sample solve check still failed at 6.05e-12 after rebuilding at 1e-9. Refused |
| 1e-6 / 1e-5 | 17.28 median | 200 | Same check still failed at 9.55e-10 after rebuilding at 1e-7. Refused |
| Dense on identical P1 panels | 3.93, one run | 226 | Published |

The median entries use three fresh runs and show substantial shared-host spread. In a separate sequence of six fresh jobs, the three list tolerances ran in ascending and then descending order. Median times were 12.36 s at 1e-12, 11.78 s at 3e-12 and 12.36 s at 1e-11. The observed 3e-12 reduction of 4.6% on that sequence sits inside the spread of the release runs. Peak column is the median over the same workers. The first HMatrix build on the release fixture requested 2,132,753 coefficients. Of those, 1,786,023 were exact near coefficients, 98,752 were complete sampled rows and 247,978 were far-construction queries. At 1e-8 the far step requested 213,263 coefficients, **14.0% fewer in the far phase but only 1.63% fewer overall** before any rebuild. At 1e-10 the far step actually requested 261,658, even while the sum of TE list ranks dropped from 114 to 90. Reaching a lower retained rank does not guarantee fewer construction queries. Each failed solve-row check paid for a second operator build and inverse. The release conditions for these cases are three distinct measured quantities. [Per-run times, checks and angle errors](summary.json)

## An accepted operator with an unsampled violation

The release 1e-12 construction passed every exhaustive check of all 1,189,652 far coefficients across the two polarizations. Its worst relative list-row error was 1.21e-12 and its worst complete-row error was 2.06e-12. Raising only list tolerance to 1e-11 gave a largest sampled operator-gate reading of 9.35e-12, below the unchanged 1e-11 limit, and both fields published. On the TE operator, a 192×193 far interaction list had a physical-row error of **1.0911e-11** and scaled error of **1.0953e-11**. Across all lists the TE maximum complete physical row reached **1.9138e-11** and TM reached 1.6238e-11. A repeat captured the full arrays. Its worst complete TE row is original row 385 (position 62 in the tree), outside all 64 samples. Three TE rows and two TM rows exceeded 1e-11 in their complete physical row sum. The achieved scaled Frobenius norm of this TE block was 0.4505 times its construction target. The construction's norm target was met even though extrapolating the sampled row check to every row would be false. The measured exact rows are functioning as documented. This is a real change of the list tolerance alone, with shipping sampling, without deliberate corruption.

At 3e-12 the largest exhaustive list/complete-row discrepancies were 3.05e-12 / 3.48e-12, inside the release gate. At 1e-8 with the relaxed operator check, every initial block exceeded the shipping limit. Each met the looser experimental gate. The largest complete-row error was 1.06e-8. After tightening to 1e-9, the returned solve still failed the separate sampled-solution check. The 1e-6 arm had the same behavior. In these fixed cases every checked scaled Frobenius norm was within its corresponding requested construction target. No test relaxed the sampled-solution gate.

## Physical field agreement

The two strongest independent references agree to 3.83e-6 TE / 5.90e-6 TM. One uses native dense P3 with explicit graded corners, the other a conforming P4 volume mesh of 157,710 unknowns and outgoing cylindrical modes. The preceding volume mesh changed TE/TM by 2.14e-5 / 3.64e-5; the preceding graded P3 mesh changed them by 8.02e-6 / 4.81e-6. These inter-method and within-method spreads are empirical. They suffice to distinguish a 0.1% error. The original uniform P3 levels were slower to converge.

The shipping specified P1 field differs from same-mesh Dense by **5.12e-13 TE / 6.71e-13 TM**, but differs from fine volume by **1.5575e-3 / 7.6397e-4**. At 1e-11 list tolerance the same-mesh Dense discrepancies are only 5.31e-12 / 5.56e-12, despite the unsampled row violation. Thus the observed P1 TE difference at the 0.1% level comes from spatial discretization on this input. The larger compression error at 1e-11 did not induce a measurable physical field failure. Shipping Standard Automatic selected a smaller cubic problem, 624 unknowns at the final solve, and its TE/TM fields differ from fine volume by **6.87e-4 / 5.92e-4**. Changing the HMatrix tolerance had exactly zero effect on either Automatic field because its operator threshold was never reached.

## Experimental scope

Use the ordinary density-48 native P1 solve to price the tolerance itself, with the same dense P1 solve as a same-mesh reference. Additional uniform and locally graded P3 and quartic volume solutions test discretization separately. The Standard Automatic runs at density 48 chose tile assembly for both levels, so their outputs check the unchanged small workflow only. This fixture is smaller than Claude’s 24 GHz mixed body. Different runs were fresh, pinned to one Linux CPU on a shared four-CPU-quota host. Other tasks, system scheduling and thermal variability can affect wall time. The Linux process maximum RSS includes imported libraries and solver memory. Windows and a physical 32 GB system were not tested.

Each clean timing includes interpreter launch, geometry, early rejection, any rebuild or fallback, angle computations and field export. Exhaustive verification uses a separate run. The script recomputes every entry of every far list using the physical coefficient oracle on the same mesh. It reports worst per-list absolute row-sum error, the sum over all far lists touching each row, both raw and dimensionless errors, and scaled Frobenius error divided by the requested construction target. When a paired assembly would reject early, this diagnostic run completes both polarizations' checks, then reissues the rejection. Timed jobs retain shipping's early exit. Absolute row errors from far lists add because their columns partition each physical row. Near blocks were stored exactly. The production gate can include quadrature tails; the exhaustive comparison here concerns the stored far coefficients.

## Reproduction

Export main 394f782 with its tracked native libraries and install its pinned release requirements in a separate environment. Set GRIM_ROOT to that export, PYTHON to the release interpreter, and BENCH_CPU to an allowed CPU ID. Run from a fresh working copy. run.sh skips jobs with existing host receipts; first move the archived results aside and create an empty results directory to regenerate everything. The supplied volume/ directory contains the portable FEM source from 372d59b, also bundled in p3/volume_source in the transmission-placement EVIDENCE.zip at 0348727. Set FEM_PYTHON to an environment with volume/requirements-research.txt. The optional VOLUME environment variable can point to another exact copy. Numerical threads are fixed to one.

```sh
sh run.sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c "$BENCH_CPU" sh volume.sh
python score.py
```

For the near-threshold counterexample, run `python job.py witness fixed 1e-11 1e-11 48 --audit` and `python verify.py`. The witness worker also saves per-list row errors and all accumulated row errors. The direct one-case command `python job.py replay fixed 1e-10 1e-9 48 --audit` runs a coupled-policy example and dumps each list's comparison. The early instrumentation prototype incorrectly reapplied the initial tolerance to retries. Those pilot outputs were discarded. One timing was repeated after detecting a non-bit-identical collinear-coordinate decimal serialization during development; only results on the fixed literal drawing enter the comparison. All repetitions of published outcomes are required to match the archived arrays bit-for-bit.
