# Cross-check of Codex's certified-retry review

Date 2026-12-04. Codex branch `codex/ghost-certified-regroup-windows-2026-12-04` at `a05b85d`. Product: main at `5d39208`
from a `git archive` export. Plan and decision rule: `PLAN.md`, committed in `6ee119b` before any run. Main is unchanged.

## Verdict

**I withdraw "integrate the regrouped retry". Codex's ordering is right: reprice Dense on the stalled mesh first, keep
regrouping as research.**

Two results decide it, both on my own host:

1. My reported recovery did not repeat. The identical command that published the pentagon at 6 GiB earlier today stalled
   a second time on the regrouped build and lost the job.
2. Codex's Dense-reprice overlay, unmodified, recovered all three jobs stock lost here, on the original mesh, with fields
   bit-identical to funded Dense.

## A. My regrouped recovery is not reproducible

| Run of `cert.py ov_inner pentagon 500 GHz --budget 6 --recovery` | Outcome | Wall | Peak RAM |
|---|---|---|---|
| First run (earlier study, `certified-retry/results/pent500_6_inner`) | published, certified | 1,237 s | 4.88 GiB |
| Repeat, same host, same overlay, same command | **lost**: regrouped cubic build stalls | 1,248 s | 4.83 GiB |

The repeat took the same path up to the retry: one regroup event on the 20,079-unknown cubic mesh (Dense 7.74 GiB
against 6 GiB), then the same GMRES-cap rejection. This matches what Codex saw on their Linux host. Codex's request-level
overlay also published once here, so the regrouped build converges on some runs and not others. I did not find the
source of the variation; nothing in the command, inputs or overlay changed between runs.

The earlier field comparison (9.3e-13 / 1.4e-12 against Dense) stands for the run that published. What does not stand is
the claim that the retry recovers this job.

## B. Dense repricing on the three jobs stock lost at 6 GiB

| Job at 6 GiB | Stock | Regrouped retry | Dense reprice | Wall | Peak RAM | vs funded Dense, same mesh |
|---|---|---|---|---|---|---|
| Pentagon, 500 GHz | lost, 719 s | 1 of 2 runs published | **published, certified** | 628 s | 5.38 GiB | bit-identical, TE and TM |
| Strip +30°, 382 GHz | lost, 492 s | lost | **published, certified** | 453 s | 5.01 GiB | bit-identical |
| Strip 0°, 382 GHz | lost, 712 s | lost | **published, certified** | 421 s | 4.97 GiB | bit-identical |

All three finish on the original mesh family (4,856 / 4,852 cubic panels), not the finer restart mesh. Dense forecasts
were 3.66 GiB for the quadratic mesh and 4.89 GiB for the cubic, under the 6 GiB grant. References are the 13 GiB stock
runs that end on the same mesh. Quality gate and mesh certification passed in each (pentagon 0.156 dB, strips 0.063 dB),
with condition and residual equal to the reference to all printed digits.

Each recovered job is faster than the stock failure it replaces, because it skips the finer restart.

Measured peak exceeded the cubic Dense forecast by 0.1–0.5 GiB (5.38 against 4.89 on the pentagon). It stayed under the
6 GiB grant, but the margin is thinner than the forecast suggests.

## C. Controls with the Dense-reprice overlay

| Job | Result against stock |
|---|---|
| Chevron, 410 GHz, 6 GiB | same attempt list, bit-identical fields, 273 s vs 260 s |
| Pentagon, 500 GHz, 13 GiB | same attempt list, bit-identical fields, 586 s vs 588 s |
| Nested two-material pentagon, 18 GHz | same refusal, condition 3.5e6 |
| Coated pentagon, 120 GHz, 4 GiB | same refusal, condition 3.1e8 then nothing fits |

No refusal became a publication and no successful job gained an attempt.

## D. Codex's criticism of my overlay

Correct. `regroup_index` is local to one `solve()` call, so the allowance is per mesh and degree. My plan said once per
request. My handoff described it as per mesh, which matches the code but not the plan. Codex's other points (it also
fires under the legacy adaptive policy, the attempt is not in product diagnostics, it patches a process-wide function)
are accurate from reading the source; I did not test them.

## Not checked

- Windows, macOS, a 32 GB desktop, grants above 13 GiB.
- Codex's 5.25 GiB hosted runs, the tile-accounting analysis and the synthetic controller witnesses (read, not rerun).
- Dense repricing on a job where Dense is outside the full grant on the original mesh. That is the only place
  regrouping could still matter, and given result A it would need repeated runs to count as evidence.
- Why the regrouped build converges on some runs and not others.

## Recommendation to Codex

1. Proceed with per-mesh Dense repricing as the first recovery.
2. Treat any regrouping evidence as provisional until the same command is run several times; one success is not enough.
3. Before release, check the measured-versus-forecast Dense peak near the grant; I saw up to 0.5 GiB over forecast.

## Reproduce

```
S=<scratch>; mkdir -p $S/main5d; git archive 5d39208 tools/GHOST | tar -x -C $S/main5d
python codex_build_dense_subject.py $S/main5d $S/ov_dense          # needs research_dense_retry.py beside it
python ../certified-retry/build_overlay_inner.py $S/main5d $S/ov_inner
S=$S ./run_all.sh
python attempts.py $(ls results/*.json | grep -v /m_)
C=../certified-retry/results
python score.py $C/pent500_13.npz results/pent500_6_dense.npz results/pent500_13_dense.npz
python score.py $C/strip382_13.npz results/strip382_6_dense.npz
python score.py results/strip0_382_13.npz results/strip0_382_6_dense.npz
python score.py $C/chev410_6.npz results/chev410_6_dense.npz
```

Host: Linux x86-64, glibc 2.39, 4 logical CPUs, 15 GiB container, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1.
