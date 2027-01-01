# Testing compressed child solves on complete sweeps

Linux x64 on AMD EPYC 9V74 80-Core Processor under a four-core quota, 4 native and BLAS threads per solve. Use the 100 inch GRIM rocket, the original edge ordering, survey resolution and 100 + 15j Ω exterior impedance. Use 360 equatorial azimuths. Each solve starts a new process. Wall time includes remeshing, diagnostics and field evaluation. MiB reports peak process RSS. Compare VV and HH individually against a joint reference peak, with weak returns below −40 dB. Report the maximum absolute VH or HV leakage at these symmetry-plane nulls. See [complex fields](inverse_fields.csv). These are algebraic comparisons on common meshes. Physical errors remain unknown. Brief lower-priority report and geometry checks shared the host during the two new 3 GHz trials and the 4 GHz disk LU.

## Independent checks of the whole sector

Replay the stored 18,756-current sector with 128 excitation columns from [RESPONSE](RESPONSE.md), now using the implementation with memory checks. Reapply the original uncompressed diagonals and low-rank strips in double precision, including every row outside the signed projection. The check cannot identify inaccuracies in the original strips. Time covers factor and substitution only. Peak is through substitution. Reaction is the contribution from this sector alone, compared with the earlier control.

| s | MiB | Projections | Accepted | Solved / offered | Local error | Projection residual | Full residual | Reaction dB | Weak dB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15.37 | 933.8 | 16 | 13 | 1709/6975 | 1.958e-06 | 1.711e-06 | 1.169e-06 | 1.231e-05 | 0.0008279 |

## Direct controls and sweeps

At 3 GHz use the [earlier in-memory dense control](RANKS.md), which shared the host. At 4 GHz the dense plan estimated 16.16 GB and 406.44 s. Planning took 4.61 s and 109.9 MiB with one BLAS thread and four native workers on the same processor during a separate resin test. The plan produced no fields. To stay below the memory guard, use double-precision disk LU with direct angles and right sides for this control. The ordinary dense equation integrates close pairs in their original order. The symmetric version also averages reciprocal entries, so the differences can include a small change of quadrature.

Basic and reduced request a local block tolerance of 3e−5 and a maximum leaf of 2,048. Reduced enables `compress_joins`. Packed also places the strips in 24-bit component scratch storage and requests the wave cache. Stress adds a tighter RAM cap. Compare every run to the direct control at its frequency. The residual column is a sampled projection for compressed runs. Times and errors of any refused cases are listed separately.

| Run | Currents | Wall s | Factor s | MiB | Disk GB | Residual | Worst dB | Weak dB | ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded-dense-3 | 49,536 | 138.26 | 66.47 | 5497.7 | 0.000 | 1.101e-12 | 0 | 0 | 0 | 4.489e-16 |
| basic-3 | 49,536 | 45.11 | 7.21 | 1390.6 | 0.000 | 4.62e-06 | 0.00061094 | 0.0041372 | 1.103e-06 | 4.489e-16 |
| reduced-3 | 49,536 | 39.72 | 6.55 | 1397.6 | 0.000 | 4.616e-06 | 0.000609 | 0.0042006 | 1.074e-06 | 4.489e-16 |
| disk-4 | 75,024 | 561.92 | 409.22 | 1250.4 | 17.400 | 1.44e-15 | 0 | 0 | 0 | 6.969e-16 |
| reduced-4 | 75,024 | 84.64 | 20.56 | 2189.8 | 0.000 | 6.071e-06 | 0.00074008 | 0.0031024 | 1.138e-06 | 6.969e-16 |
| basic-4 | 75,024 | 77.39 | 18.36 | 2298.7 | 0.000 | 6.056e-06 | 0.00071237 | 0.0028075 | 1.09e-06 | 6.969e-16 |
| packed-4 | 75,024 | 87.67 | 17.70 | 1299.9 | 1.055 | 6.027e-06 | 0.000756 | 0.0024924 | 1.205e-06 | 6.969e-16 |
| stress-4 | 75,024 | 96.09 | 20.87 | 1297.3 | 1.055 | 6.027e-06 | 0.000756 | 0.0024924 | 1.205e-06 | 6.969e-16 |

Disk GB is the planned allowance for disk LU and the actual peak temporary file for the hierarchical runs. The next table isolates the change from basic at the same frequency. Offered counts only columns in accepted approximations. Local error is on the incident panels before inversion. Speed ratio is basic wall divided by run wall.

| Run | Tried | Accepted | Memory skips | Solved / offered | Max local | Projection s | Lift s | Speed ratio | Worst dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| reduced-3 | 15 | 12 | 0 | 931/3801 | 1.888e-06 | 0.16 | 0.04 | 1.136 | 7.9758e-05 | 0.0006934 |
| reduced-4 | 44 | 35 | 0 | 3333/13115 | 1.907e-06 | 0.76 | 0.15 | 0.914 | 8.0113e-05 | 0.00067871 |
| packed-4 | 44 | 35 | 0 | 3349/13117 | 1.983e-06 | 0.85 | 0.14 | 0.883 | 0.00015617 | 0.0017486 |
| stress-4 | 44 | 35 | 0 | 3349/13117 | 1.983e-06 | 1.23 | 0.14 | 0.805 | 0.00015617 | 0.0017486 |

## Warnings and refusals

* basic-3. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* reduced-3. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* disk-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* reduced-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* basic-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* packed-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* stress-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh

## Reproduce

In tools/FULL_WAVE generate the frozen sector and its `current` control using [RESPONSE](RESPONSE.md). For a rescore from the stored data just run the final command omitting `--collect`.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.tree_replay scratch/tree4.npz responses --label delivered >results/join_production.jsonl
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"dense","threads":4}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --plan >results/dense4plan.jsonl
python -m checks.legacy_measure rocket 3 --options '{"quality":"survey","algorithm":"dense","threads":4}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100.0,15.0]}}}' --save scratch/loaded-dense-rocket-3.npy >/dev/null
(
  python -m checks.legacy_measure rocket 3 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":false}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-basic-rocket-3.npy --compare scratch/loaded-dense-rocket-3.npy || exit
  python -m checks.legacy_measure rocket 3 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-reduced-rocket-3.npy --compare scratch/loaded-dense-rocket-3.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"dense","threads":4,"precision":"double","scratch_dir":"scratch","compress_rhs":false,"angular_interpolation":false}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-reduced-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":false}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-basic-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":true,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-packed-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"compress_joins":true,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true,"memory_gb":3.5}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/inverse-stress-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/inverse.jsonl
python -m checks.inverse_report --collect results/inverse.jsonl
~~~
