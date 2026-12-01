# Storing Dense's original coefficients on a discrete GPU

The configured 2-D solver runs on the CPU. GHOST already has a diagnostic CuPy solve, CPU BLAS thread controls and a temporary disk copy of the original Dense matrix under pressure. A different experiment would keep that original, in complex128, in discrete GPU memory. The CPU would retain its pivoted LU, condition diagnostics and geometry code. The change would move the full-equation residual matrix products to the GPU. This would benefit only jobs that would otherwise pay to reread the original from disk or need substantial residual-product time.

## Current-main trace

I ran an off-centre coated cylinder (10 GHz, 968 P1 panels, 1,496 unknowns per polarization, 360 monostatic angles, one CPU thread) through the compiled Linux solver twice in fresh processes, retaining prediction, quality checks and analytic coated-cylinder reference. The production tree is identical to main at 3087561. I forced disk or memory for the original matrix so that the storage behavior could be observed cheaply.

| Measurement | Disk original | RAM original |
| --- | ---: | ---: |
| Original-matrix writes, full reads for products, full reads for restore | 2, 4, 1 | 0, 0, 0 disk operations |
| Columns per residual product, each polarization | 256 then 104 | 256 then 104 |
| Quality passed | yes | yes |
| Worst TE, TM errors relative to the analytic reference | 7.77e-4, 6.58e-4 | identical |
| OS physical bytes read by the process | 0 | 0 |

Every stored angle and field array was bit-identical. Each matrix was 35,808,256 bytes. The disk trace called for 250,657,792 bytes of logical matrix I/O. The page cache served the reads. The seven measured spool operations, including the full residual multiplications and initial writes, occupied 2.866 s of this 70.337 s solve. Removing their entire measured duration would save 4.1% in this job. RAM mode allowed paired-polarization assembly, cutting operator calls from four to two. The whole time difference between the two modes therefore cannot be attributed to file I/O. Runs shared a busy host and give no precise timing comparison or general upper bound.

A GPU holding the exact original would have uploaded two matrices, restored one and transferred the four solution and residual blocks both directions if it returned full residual arrays. That would move 141,892,608 bytes on the CPU/device link for this trace. This estimate assumes no device-side reductions or pipelining. The real alternatives are CPU BLAS with data in RAM and the filesystem cache, as well as actual physical disk reads when the machine is under pressure.

## Hardware and feasibility

At 23,936 unknowns, a complex128 matrix takes 8.54 GiB. One 180-column block takes 65.74 MiB. A hypothetical device store with 12 GiB *free*, an 80% admission budget, 64 MiB extra workspace and room for two 180-column blocks would fit up to 25,119 unknowns. This is an illustrative storage calculation; GPU driver and library allocations may lower it. The existing low-level CuPy admission check budgets four coefficient arrays, three RHS arrays and 64 MiB on the same device and allows about 12,582 unknowns. The proposed storage approach also requires a full CPU LU factor and its workspace at the same time. A GPU sharing the system's RAM would not add independent physical capacity.

Older complete jobs already bound simple acceleration of one phase. On a prior 11,968-unknown cylinder (four threads, 360 angles) CPU Dense spent 38.9 s factorizing in 84.9 s, including 22.1 s in assembly. Free factorization would still leave 46.0 s. Compressed solved it in 63.0 s. Modern disk admission must also be used in comparisons: an old 23,936-unknown case went from 2,716 s and 5,949 GB of physical reads to 591 s and 64.2 GB through resident-memory and batch planning alone. The uncorrected disk path would be an inappropriate baseline. A previous pivoted blocked disk LU prototype at 8,000 unknowns cut peak process RSS in the standalone test from 2.036 to 0.318 GiB. Total time for the refined test increased from 18.78 to 149.81 s (factorization alone rose from 13.34 to 121.61 s). It addressed capacity, with no evidence for arbitrary-geometry speedups.

## Decision

Keep the GPU-original idea conditional on a target desktop where Dense runs out of RAM for the original, separate VRAM is sufficient, full-equation residual reads or calculations take a large share of actual wall time, and the best correct shipping alternative is slower. Before integration, charge CPU/device transfers, CUDA setup, restoration, condition estimation and cleanup. Compare 180 and 360 angles, both polarizations and all complex fields against CPU Dense and Compressed, and confirm correct fallback under device pressure. A GPU offload of ordinary diagnostic LU alone does not establish a win for GUI users.

No CUDA device, Windows GPU or physical 32 GB desktop was available. This is a CPU access trace and a conditional hardware hypothesis. There was no GPU implementation or timing.

## Reproduction

Export main at 3087561 to a local directory and Claude's review at 80a4d9a to another. From this directory with NumPy and SciPy installed:

```sh
AUDIT="$CLAUDE_ROOT/audits/claude-2026-11-26/ghost-backend-audit"
python probe.py "$MAIN_ROOT" "$AUDIT" 528 360 disk results
python probe.py "$MAIN_ROOT" "$AUDIT" 528 360 memory results
```

Raw field arrays, traffic events and timing records are beside this note. The archived CPU-stage numbers are in Claude's `REPLY_TO_CODEX_REVIEW_2.md` and `REPLY_TO_CODEX_REVIEW_4.md` in the named audit; the disk LU numbers are in `audits/codex-2026-11-12/solver-workflow-experiments/HANDOFF_SOLVER_WORKFLOW_EXPERIMENTS.md` at b3c6b7c. The shipping CPU-only setting and diagnostic CuPy logic are in `tools/GHOST/README.md` under “GPU scope” and `tools/GHOST/ghost_backend/twod/solver.py`; the CPU factor and storage implementation are in `tools/GHOST/ghost_backend/linalg/dense.py` and `residual_spool.py`.
