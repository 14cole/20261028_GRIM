# Low-rank incident fields within a direct factor

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, 4 threads. Each row starts a fresh process, reloads the same 18,756-unknown physical sector from the [tree study](TREES.md) and applies the resulting factors to the same 128 columns. The assembly of the frozen data, the reload and the separate full-row check are outside the factor and solve times. MiB is process high water through the solve. Factor size in MB uses decimal units.

At a symmetric join an upper rectangle Q V requires two inverse images, one for Q at the left child and one for Vᵀ on the right. For a descendant more distant from the join try approximating its input B by U W. Solve A X = U and expand X W. The closer child and the corrections between the children still act on all columns. This change is internal to factorization. The final incidence angles and checks remain the same.

Full skips the trial. Wide works on Bᵀ, tall on B. Left and right restrict wide to Q or Vᵀ respectively. Stop attempting compression before the expected cost exceeds the dense application. For a panel of k columns and n rows, let h be the factor storage in complex scalars divided by n. Limit the rank to floor(0.9 min(0.48k, kh/(h+3k))). Skip limits below 48. A rejected projection leaves the original solve available. The approximation uses the same measured residual as the main range finder. There is no scratch displacement or production memory accounting for these extra temporary arrays.

## Cost

| Label | Trial | Min rows | Local tol | Trials | Used | Rank / input | Reduce s | Lift s | All joins s | Total s | CPU s | MB | MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rsp-full | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.816 | 16.796 | 66.794 | 584.6 | 933.5 |
| rsp-wide | wide | 900 | 2e-06 | 16 | 13 | 1723/6975 | 0.451 | 0.092 | 7.861 | 15.231 | 59.637 | 584.6 | 933.5 |
| rsp-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.445 | 0.093 | 7.601 | 13.930 | 55.236 | 584.6 | 933.5 |
| rsp-right | right | 900 | 2e-06 | 9 | 8 | 1056/4632 | 0.280 | 0.077 | 8.756 | 15.598 | 61.754 | 584.6 | 933.3 |
| rsp-left | left | 900 | 2e-06 | 7 | 5 | 667/2343 | 0.199 | 0.022 | 8.662 | 16.335 | 64.589 | 584.6 | 933.8 |
| rsp-loose | wide | 900 | 1e-05 | 16 | 14 | 1611/7638 | 0.500 | 0.085 | 7.783 | 14.003 | 55.369 | 584.6 | 933.5 |
| rsp-top | wide | 3000 | 2e-06 | 2 | 1 | 72/503 | 0.108 | 0.009 | 7.865 | 14.325 | 56.952 | 584.6 | 933.7 |
| rsp-tall-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.543 | 0.092 | 8.727 | 16.982 | 65.951 | 584.6 | 933.5 |
| rsp-tall-full | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.731 | 16.015 | 61.797 | 584.6 | 933.6 |
| rsp-tall-right | right | 900 | 2e-06 | 9 | 8 | 1056/4632 | 0.257 | 0.072 | 7.707 | 14.033 | 55.484 | 584.6 | 933.5 |
| rsp-full-full | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.770 | 15.718 | 61.988 | 584.6 | 933.6 |
| rsp-full-right | right | 900 | 2e-06 | 9 | 8 | 1056/4632 | 0.305 | 0.086 | 8.994 | 15.385 | 60.756 | 584.6 | 933.7 |
| rsp-full-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.473 | 0.100 | 7.743 | 13.916 | 55.320 | 584.6 | 933.6 |
| rsp-right-right | right | 900 | 2e-06 | 9 | 8 | 1056/4632 | 0.265 | 0.072 | 7.761 | 13.910 | 54.878 | 584.6 | 933.6 |
| rsp-right-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.507 | 0.095 | 7.429 | 13.604 | 54.037 | 584.6 | 933.7 |
| rsp-right-full | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.307 | 15.083 | 59.634 | 584.6 | 933.6 |
| join-control-control | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.828 | 17.516 | 68.395 | 584.6 | 933.7 |
| join-control-reuse | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.057 | 14.728 | 58.085 | 584.6 | 933.5 |
| join-control-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.541 | 0.101 | 8.519 | 15.312 | 59.766 | 584.6 | 933.8 |
| join-control-both | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.529 | 0.099 | 8.323 | 15.099 | 59.586 | 584.6 | 933.5 |
| join-both-both | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.584 | 0.111 | 8.833 | 15.671 | 62.117 | 584.6 | 933.7 |
| join-both-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.451 | 0.094 | 7.676 | 14.725 | 58.373 | 584.6 | 933.5 |
| join-both-reuse | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 7.768 | 13.844 | 55.063 | 584.6 | 933.8 |
| join-both-control | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.394 | 14.493 | 57.624 | 584.6 | 933.7 |
| join-reuse-reuse | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 8.586 | 15.018 | 59.655 | 584.6 | 933.8 |
| join-reuse-both | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.586 | 0.102 | 8.676 | 15.344 | 61.012 | 584.6 | 933.7 |
| join-reuse-control | full | 900 | 2e-06 | 0 | 0 | – | 0.000 | 0.000 | 7.948 | 14.078 | 55.966 | 584.6 | 933.6 |
| join-reuse-tall | tall | 900 | 2e-06 | 16 | 13 | 1709/6975 | 0.492 | 0.153 | 8.179 | 14.742 | 58.141 | 584.6 | 933.8 |

Rank / input sums over successful trials only. Time in all joins includes failed projections and lifts. Total covers factorization and substitution.

## Physical sector checks

Full residual uses all rows of the assembled strips and the maximum over the right sides. This check includes the change to the child solves but cannot detect errors in the initial strips. Compare currents and reactions with the original 1,536 threshold control. A single sector does not give the total far field. Use the joint peak of the reference reactions for the −40 dB floor.

| Label | Projected | Full residual | Worst column | Current change | Reaction Δ / peak | Worst dB | Weak worst dB |
|:---|---:|---:|---:|---:|---:|---:|---:|
| rsp-full | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| rsp-wide | 1.802e-06 | 1.213e-06 | 18 | 3.266e-06 | 7.358e-08 | 1.203e-05 | 0.0007006 |
| rsp-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| rsp-right | 1.769e-06 | 1.147e-06 | 15 | 2.746e-06 | 6.367e-08 | 1.081e-05 | 0.001547 |
| rsp-left | 1.697e-06 | 1.191e-06 | 18 | 2.953e-06 | 4.841e-08 | 1.022e-05 | 0.0004759 |
| rsp-loose | 2.945e-06 | 2.886e-06 | 20 | 8.223e-06 | 9.717e-08 | 3.588e-05 | 0.0006751 |
| rsp-top | 1.672e-06 | 1.127e-06 | 15 | 2.57e-06 | 4.649e-08 | 8.608e-06 | 0.0006434 |
| rsp-tall-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| rsp-tall-full | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| rsp-tall-right | 1.769e-06 | 1.147e-06 | 15 | 2.746e-06 | 6.367e-08 | 1.081e-05 | 0.001547 |
| rsp-full-full | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| rsp-full-right | 1.769e-06 | 1.147e-06 | 15 | 2.746e-06 | 6.367e-08 | 1.081e-05 | 0.001547 |
| rsp-full-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| rsp-right-right | 1.769e-06 | 1.147e-06 | 15 | 2.746e-06 | 6.367e-08 | 1.081e-05 | 0.001547 |
| rsp-right-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| rsp-right-full | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| join-control-control | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| join-control-reuse | 1.647e-06 | 1.11e-06 | 15 | 2.373e-06 | 5.081e-08 | 8.931e-06 | 0.001113 |
| join-control-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| join-control-both | 1.707e-06 | 1.17e-06 | 18 | 2.872e-06 | 4.029e-08 | 1.305e-05 | 0.0009014 |
| join-both-both | 1.707e-06 | 1.17e-06 | 18 | 2.872e-06 | 4.029e-08 | 1.305e-05 | 0.0009014 |
| join-both-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |
| join-both-reuse | 1.647e-06 | 1.11e-06 | 15 | 2.373e-06 | 5.081e-08 | 8.931e-06 | 0.001113 |
| join-both-control | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| join-reuse-reuse | 1.647e-06 | 1.11e-06 | 15 | 2.373e-06 | 5.081e-08 | 8.931e-06 | 0.001113 |
| join-reuse-both | 1.707e-06 | 1.17e-06 | 18 | 2.872e-06 | 4.029e-08 | 1.305e-05 | 0.0009014 |
| join-reuse-control | 1.651e-06 | 1.115e-06 | 15 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 |
| join-reuse-tall | 1.711e-06 | 1.169e-06 | 18 | 2.838e-06 | 4.2e-08 | 1.231e-05 | 0.0008279 |

## Repeats in different orders

All variants attempt the same packed diagonal from 768 unknowns. The reference reaction above uses the archived threshold 1,536. The first set of exploratory runs is excluded from medians. Each row below uses the full set of labeled repeats in the first two tables. Time ratios can vary with host load.

The second set (join) tries overwriting two reduced right sides by BLAS subtraction and triangular solve. It retains the original response inputs until both test products are formed. Reuse chooses in-place subtraction, tall uses only the distant low-rank response and both applies the two changes.

| Test | Runs | Median joins s | Median total s | Min–max s | Median CPU s | Peak MiB | Max full residual | Worst weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| rsp-tall | 3 | 7.743 | 13.916 | 13.604–16.982 | 55.320 | 933.7 | 1.169e-06 | 0.0008279 |
| rsp-full | 3 | 8.731 | 15.718 | 15.083–16.015 | 61.797 | 933.6 | 1.115e-06 | 0.001365 |
| rsp-right | 3 | 7.761 | 14.033 | 13.910–15.385 | 55.484 | 933.7 | 1.147e-06 | 0.001547 |
| join-control | 3 | 8.394 | 14.493 | 14.078–17.516 | 57.624 | 933.7 | 1.115e-06 | 0.001365 |
| join-reuse | 3 | 8.057 | 14.728 | 13.844–15.018 | 58.085 | 933.8 | 1.11e-06 | 0.001113 |
| join-tall | 3 | 8.179 | 14.742 | 14.725–15.312 | 58.373 | 933.8 | 1.169e-06 | 0.0008279 |
| join-both | 3 | 8.676 | 15.344 | 15.099–15.671 | 61.012 | 933.7 | 1.17e-06 | 0.0009014 |

## Reproduce

Use tools/FULL_WAVE. The first commands generate the frozen sector and control currents. Use the original processor dispatch and the historical tie order. Omit all but the final command to use committed measurements.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.tree_data scratch/tree4.npz --historical --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
python -m checks.tree_replay scratch/tree4.npz current --label current
(
  python -m checks.response scratch/tree4.npz rsp-full full --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-wide wide --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-tall tall --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-right right --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-left left --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-loose wide --minimum 900 --batch 64 --tolerance 1e-05 || exit
  python -m checks.response scratch/tree4.npz rsp-top wide --minimum 3000 --batch 64 --tolerance 2e-06 || exit
) >results/response4.jsonl
(
  python -m checks.response scratch/tree4.npz rsp-tall-tall tall --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-tall-full full --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-tall-right right --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-full-full full --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-full-right right --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-full-tall tall --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-right-right right --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-right-tall tall --minimum 900 --batch 64 --tolerance 2e-06 || exit
  python -m checks.response scratch/tree4.npz rsp-right-full full --minimum 900 --batch 64 --tolerance 2e-06 || exit
) >results/response_repeat.jsonl
(
  python -m checks.join_control scratch/tree4.npz join-control-control control || exit
  python -m checks.join_control scratch/tree4.npz join-control-reuse reuse || exit
  python -m checks.join_control scratch/tree4.npz join-control-tall tall || exit
  python -m checks.join_control scratch/tree4.npz join-control-both both || exit
  python -m checks.join_control scratch/tree4.npz join-both-both both || exit
  python -m checks.join_control scratch/tree4.npz join-both-tall tall || exit
  python -m checks.join_control scratch/tree4.npz join-both-reuse reuse || exit
  python -m checks.join_control scratch/tree4.npz join-both-control control || exit
  python -m checks.join_control scratch/tree4.npz join-reuse-reuse reuse || exit
  python -m checks.join_control scratch/tree4.npz join-reuse-both both || exit
  python -m checks.join_control scratch/tree4.npz join-reuse-control control || exit
  python -m checks.join_control scratch/tree4.npz join-reuse-tall tall || exit
) >results/join_reuse.jsonl
python -m checks.response_report results/response4.jsonl results/response_repeat.jsonl results/join_reuse.jsonl
~~~
