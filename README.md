# GHOST 2D · Frequency scheduling and near-panel assembly

**20 December 2026 · Isolated Linux experiments on [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) · No production changes**

[Methods](METHODS.md) · [Replay guide](REPLAY.md) · [Timings](tables/sweeps.csv) · [Worker trace](tables/frequencies.csv) · [Numerical comparisons](tables/) · [Offline checks](src/check.py)

**Prioritize native near-panel arithmetic for independent validation.** It improved all 15 matched trials on six asymmetric meshes, with bit-identical far fields. **Keep the scheduler as a separate candidate.** Its much larger gains came from a particular constraint on the worker pool and required more memory on the three repeated cases. Preserve live resource checks, per-frequency meshes, full precision, and existing tolerances.

## Frequency throughput

Stock GHOST already runs frequencies concurrently. With a four-core budget it can launch three single-thread workers based on the smallest jobs. Some large jobs then wait, or build a matrix only to discover insufficient headroom for the LU copy. The prototype prices two workers with two cores each and uses a portion of the capacity left over after reserving the largest simultaneous jobs. No nominal RAM cap was raised.

| Repeated sweep | Cap GiB | Main → scheduled, s | Less time | Peak RSS MiB |
|---|---:|---:|---:|---:|
| Asymmetric PEC, 7 frequencies, 0.8–3.5 GHz | 3.34 | 32.33 → 15.98 | 50.6% | 733 → 946 |
| Magnetic dielectric, 8 frequencies, 6–36 GHz | 3.30 | 24.57 → 16.82 | 31.5% | 894 → 1,081 |
| Airfoil, 6 frequencies, 0.28–0.95 GHz | 3.41 | 24.41 → 16.75 | 31.4% | 832 → 1,086 |

Two runs per arm, median elapsed and median sampled aggregate RSS. The comparisons use [main and fund](tables/schedule.csv) with identical operator code. Each frequency requests VV and HH at 361 azimuths. Main switched to a compressed backend on some frequencies. Both funded runs stayed dense on all three sweeps. These gains include avoiding work on unsuccessful attempts. They do not predict performance on long high-frequency compressed runs. Some memory peaks grew by up to 31% on this group.

**Controls and counterexamples**

- Cutting the worker count without funding the copy made airfoil **45% slower**, at 35.37 s. All six dense attempts failed in each repeat. This rejects a simple always-use-two policy.
- Using just one frequency at a time with four cores took 22.61 s on the magnetic sweep and 22.96 s on the airfoil. For a sweep dominated by one 44 GHz solve, serial was already competitive at 14.77 s, versus 13.23 s with the scheduler and 21.15 s with main.
- With a 7.5 GiB cap on the same eight-frequency magnetic sweep, both policies kept four workers. The respective times were 16.03 s and 13.63 s. A rotated 80 µm dielectric gap kept three workers. Its small difference is within observed timing variation.
- The held-out coated PEC swept seven frequencies from 1 to 9 GHz. A late grant overwrite caused one parent retry. [Preserving that grant](src/floor.py) removed it in two repeats. Main took 5.35 s and the corrected combined runs took 4.25 and 4.05 s. This last comparison includes both scheduling and assembly. [Fault details](METHODS.md#late-grant-regression).
- A separate fresh run using per-frequency recovery files on RAM-backed storage completed the airfoil sweep in [24.62 s on main](tables/recovery-foil-main.json) and [16.20 s with scheduled grants](tables/recovery-foil-reserve.json). Peak RSS grew from 829 to 1,082 MiB. Reopening the latter reproduced the in-memory scheduled fields exactly. This is one Linux pair.
- Serial, generous-memory and most held-out comparisons have just one trial per configuration. Scheduling should be challenged on a quiet reference host and on larger mixed-backend workloads before product use.

## Faster assembly

Move real-valued geometry work for adjacent and nearby P1 panels into a small [native loop](src/near.c). Preserve the Green function library, basis, quadrature orders, acute correction and final complex matrix products. The [NumPy comparator](tables/assembly.csv) is the earlier adjacent-panel optimization.

| Geometry | Unknowns | Operator stage, s | Total, s | Less total time |
|---|---:|---:|---:|---:|
| Asymmetric PEC | 1,080 | 1.126 → 0.886 | 2.298 → 2.013 | 12.4% |
| Asymmetric PEC | 2,160 | 3.029 → 2.499 | 6.323 → 5.713 | 9.6% |
| Two lossy dielectrics, hierarchical | 1,040 | 1.844 → 1.507 | 3.182 → 2.810 | 11.7% |
| Two lossy dielectrics, hierarchical | 2,080 | 3.742 → 3.112 | 6.856 → 6.306 | 8.0% |
| Lossy magnetic dielectric | 1,000 | 0.895 → 0.647 | 1.622 → 1.348 | 16.9% |
| Lossy magnetic dielectric | 2,000 | 1.964 → 1.526 | 4.138 → 3.631 | 12.2% |

Single thread, median of three rounds for the first size and two for the doubled mesh, in rotated or reversed order. [39 complete solver measurements](bench/) include nine NumPy controls. Native reduced operator time by 16.9–27.7%. Median process RSS changes ranged from −2.6% to +0.2%. There is no consistent memory benefit. Every arm produced the same field digest for each mesh. Recorded inverse rank, operator rank, retained bytes and coefficient counts agreed where applicable. Do not extrapolate the percentage to cases dominated by far interactions or factorization.

## Accuracy

- All **205,770 complex fields** from 42 scheduled sweeps, including controls and repeats, were checked against same-mesh direct dense LU for each polarization. Maximum error was **2.55 × 10⁻¹² or less** of peak, against a 10⁻¹⁰ target. The largest magnitude and phase differences were 3.76 × 10⁻¹⁰ dB and 3.67 × 10⁻⁹ degrees. None of these sweep references sampled below −80 dB. The proposed engineering criterion remains unqualified there.
- **34,656 worker solution columns** from separate combined replays, **5,054** from the corrected coating replay and **4,332** from six isolated assembly audits were checked on every dense row. The largest physical and equilibrated errors were 7.14 × 10⁻¹⁴ and 2.28 × 10⁻¹³ or less, both within 10⁻¹². The largest assembly-audit field discrepancy was 4.33 × 10⁻¹² of peak. [Per-case evidence](tables/) and [metric definitions](METHODS.md#physical-validation).
- Independent PEC-cylinder series at five frequencies including two interior resonance controls gave worst relative field errors of 0.003207 at 128 panels and 0.0007964 at 256. This is consistent with second-order convergence. Absolute physical error is still limited by the mesh. Asymmetric material results establish numerical agreement on those meshes.
- [188 existing tests](bench/suite.txt) passed on the combined prototype before the late grant adjustment. The corrected scheduler passed [seven focused tests](bench/final-scheduler.txt) including 2,000 budget cases, [3,000 more randomized partner checks](bench/grant.txt) and the coating retests. [216 kernel comparisons](bench/near.json) matched 15,552 complex entries exactly. Two deliberately refused worker requests recovered with no missing or duplicated output.

## Integration decision

Keep the scheduling and assembly work independent. The Windows performance reference, real storage and commit pressure, more than four cores, high-order panels, deep nulls and very large compressed sweeps require further testing. The C prototype is a Linux research shim. Do not ship its loader as-is. A production implementation would need the existing library build and provenance path, safe Python fallback and cross-platform comparison. No additional accuracy option is proposed.
