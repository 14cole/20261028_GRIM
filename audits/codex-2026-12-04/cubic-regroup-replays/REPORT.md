# All three regrouped P3 replays refused at the first adjoint GMRES restart

On one Ubuntu runner, three fresh processes assembled the 20,079-unknown pentagon mesh, admitted the tighter inverse and stopped at the same TE condition probe. The 30-degree regrouped ordering remains a research result. These trials produced no fields to compare with the archived same-mesh Dense reference.

| Fresh process | Benchmark wall seconds | External peak RSS, GiB | Headroom at inverse upgrade, GiB | Outcome |
| --- | ---: | ---: | ---: | --- |
| 1 | 268.7 | 3.563 | 3.338 | Adjoint probe stalled |
| 2 | 262.0 | 3.930 | 3.032 | Adjoint probe stalled |
| 3 | 258.8 | 3.604 | 3.340 | Adjoint probe stalled |

All three had the required 2.021 GiB of headroom for the upgrade. The working inverse occupied 723,366,248 bytes at tolerance 1e-8 and the replacement occupied 750,492,104 bytes at 1e-10. The headroom readings varied by 0.308 GiB across otherwise identical runs. Each trial made the same decision.

- **Matrix construction.** The same two operators appeared in the same execution order. Their node-coordinate, permutation and sampled-row hashes matched across trials. All 512 near, 912 far and 96 dense-far block records matched, including index and coefficient/factor array hashes.
- **Inverse and probes.** Every recorded recursive LU and pivot-array digest matched across trials, spanning 1,022 node records across the working and upgraded TE inverses. Both GMRES right-hand sides and initial-iterate hashes matched. All 33 pre-field backward-error trace records, including the iterates and residual hashes, matched. Low-rank factor array shapes were not stored separately, so this comparison does not supply a rank table.
- **Reason for refusal.** Each second GMRES call was the adjoint condition probe. Its first restart moved the worst backward error from 9.158306564e-6 to 7.043068480e-6. The reduction was 23.1%. Shipping requires a halving. The guard therefore rejected the preconditioner after at most 20 iterations, before reaching the 120-iteration cap. All three refusals carried a 7.12 GiB Dense advisory against the 6 GiB grant.
- **What varied.** The only change in the solver traces after excluding time and external peak RSS was the available memory recorded in the upgrade event. The third process enumerated the same two BLAS libraries in reverse order in the host metadata. The enumeration order had no observed effect.

The three runs isolate the final mesh of Claude’s finer certified mesh family. They use the same submitted pentagon, 500 GHz, cubic basis, 6,693 panels, 180 monostatic incidences, 6 GiB and spatial rotation of 30 degrees. They start immediately at that mesh using a fresh process and explicit Compressed. An earlier mesh or rejected attempt in a complete Automatic job can leave a different allocator history or a different live resource grant. These data identify why the hosted runs refused. They cannot establish why Claude’s earlier full job published on a different host.

## Reproduce and inspect

The complete host package list, CPU, input hashes, external time records and unabridged per-event JSONL records are in EVIDENCE.zip. Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, Xeon 6975P-C, Ubuntu 24.04. Shipping code is 5d39208, with tools/GHOST tree 863666cf4f3043120f861a726e180978fe0f8b6b. Code and run plan were pinned at c1e633c before execution. Run 47397822601 produced artifact 15874049197. Its archive SHA-256 is d1b40e2a886d8a9a68cc73461b5e22d805f80ac2a9da1db797641ded161cfb00.

From the repository root, after installing the pinned packages listed in .github/workflows/cubic-regroup-replays.yml, run the following commands.

    D=audits/codex-2026-12-04/cubic-regroup-replays
    export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
    bash "$D/run.sh"
    python "$D/summarize.py" results "$D/pent500_ref_dense.npz" summary.json

For analysis of the existing measurements, unpack EVIDENCE.zip and pass its directory as the first argument to summarize.py. The runner records a numerical refusal in the JSONL outcome. The shell exit code records whether the harness completed.
