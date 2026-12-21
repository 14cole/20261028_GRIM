# GHOST 2D · Alternative solver architectures

[Roadmap](../ROADMAP.md) · [Engineering guide](README.md) · [Scope of evidence](../validation/BREADTH.md) · [Numerical scorecard](../validation/SCORECARD.md)

## NVIDIA deployment constraint

Only pursue a path requiring **zero additional installation on the user's machine**. No driver update, CUDA toolkit, separate runtime, Python package, compiler, environment modification or service. No hidden downloads or setup scripts. A CUDA-capable device alone does not establish that a particular library is available.

At [9031e3af](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/README.md#gpu-scope), configured 2D solves use CPU execution. The optional [CuPy and cuSOLVER diagnostic](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/twod/solver.py#L318-L395) does not accelerate a configured solve.

A possible feasibility study would use the existing NVIDIA driver interface to load a precompiled kernel included with the application. Building that kernel would happen away from the user's machine. Check compatibility and packaging before a prototype. Driver availability, numerical throughput and suitability of the desktop are unverified. On a separately authorized idle Windows test, record the existing driver, model, VRAM, supported features and native double-precision performance. If unsuitable, stay on CPU. Count initialization, host and device memory peaks, transfers, synchronization and recovery. Ensure CPU-only machines start and solve normally. No desktop changes or production integration are authorized by this note.

## What the FMM studies measured

At a fixed frequency, each new monostatic illumination changes the right-hand side. A factorization can serve many incident directions. The fast multipole method (FMM) accelerates the application of the interaction operator. An iterative solver can still need many applications for each new group of incident fields. Many receive directions for one illumination are a different workload.

The following are historical research comparisons on dielectric stars, using different implementations. Compare within a row only. These are archived measurements, not new timings on current main.

| Unknowns | Incident angles | Compressed time / peak GiB | FMM time / peak GiB | Source and scope |
|---:|---:|---:|---:|---|
| 8,192 | 180 | 46.83 s / 0.701 | 410.08 s / 0.448 | [Stored basis](https://github.com/14cole/20261028_GRIM/blob/27afe8f3fb523a0a61f2a99ebb77e9e2708f16d7/audits/codex-2026-11-15/stored-basis-review/HANDOFF_STORED_BASIS_REVIEW.md) · compute time, single pair |
| 32,768 | 180 | 415.75 s / 3.706 | 3,943.94 s / 1.712 | [Right-preconditioned block method](https://github.com/14cole/20261028_GRIM/blob/9ce0f99e362c99313e27b0637fbca196d853a09a/audits/codex-2026-11-15/monostatic-sweep-review-response/REVIEW_RESPONSE.md) · compute time, review of recorded runs |
| 65,536 | 2 | 6,226.94 s / 12.039 | 1,659.69 s / 3.572 | [Matched controls](https://github.com/14cole/20261028_GRIM/blob/0b0c50808d94ba8b3316cb1e70816a61312d1014/audits/codex-2026-11-14/fmm-matched-ablation-review/REVIEW_OF_CLAUDE_65K_ABLATION.md) · whole process, capped Compressed versus mixed-storage FMM |

On the 65,536-unknown case, the solve stage for **both** incident fields took 9.81 s with the capped compressed method and 228.92 s with mixed-storage FMM. FMM won overall by avoiding expensive construction. Neither the angle count nor the number of unknowns alone predicts a crossover. The cases vary in both. Do not extrapolate a 361-angle time by multiplying the cost per angle.

## What would justify another experiment

1. **Reuse across angles.** If assembly or storage dominates across families, investigate an H² or hierarchical semiseparable representation that shares bases across levels and supports reusable direct or approximate factors. First measure achievable ranks, construction work, factor fill and stability at increasing electrical sizes. Include thin gaps and high contrast. Stop if constructing the bases or factors erases the benefit.
2. **FMM with a distinct hypothesis.** Consider a case that exceeds the existing memory budget, or an algorithm that demonstrably reduces accurate operator applications across many right-hand sides. Review [previous block and recycling trials](https://github.com/14cole/20261028_GRIM/blob/384db52e048611efb61d22a630fe66af8e50a203/audits/codex-2026-11-14/monostatic-sweep-investigation/HANDOFF_MONOSTATIC_SWEEPS.md) and [restart and replay qualifications](https://github.com/14cole/20261028_GRIM/blob/69ebb2734d7c3eb33772d0d02937e11e84e05dbe/audits/codex-2026-11-15/stored-basis-response-check/REVIEW_RESPONSE.md) before allocating compute.
3. **Matched experiment.** Pin current main at trial time. Hold geometry, physical size, mesh, frequency, materials and budgets fixed while varying incident count, for example 2, 24, 180 and 361. Compare the full 0–360° VV/HH result with realistic reconstruction and direct-RHS controls. Record independent RHS count and handling of the repeated endpoint. Repeat at increasing sizes on unrelated asymmetric families and hold out new shapes. Separate cold setup, factor reuse, iterations, operator applications, field projection, retries and total latency. Report capacity wins separately from speed.
4. **Decision.** Preserve the existing numerical checks, condition limits and hardware budgets. Audit dense agreement where feasible, independent physical references, convergence, nulls and recovery. Require independent review and Windows evidence before proposing a broadly automatic change. Keep the user interface simple.

## What the first nested-basis screen ruled out

[G2D-0043](https://github.com/14cole/20261028_GRIM/blob/83b888a7da84d2f5bd837e060b25a8b46f31745b/README.md) tested numerical conversion of existing hierarchical lists and a separate idea, storing small LU block inverses for forward preconditioning. Sixteen P1 geometries across eight families showed a median 10.9% increase in matrix payload for nested conversion. Eight cases showed faster block applications with 33.5% more inverse storage. Angular compression reduced the larger bridge to factor applications with just 33 or 7 columns. Setup-inclusive checked solves lost time on that case. No general gain in the three repeated 361-angle comparisons, all at or below 3,509 unknowns. Both prototypes remain research only. The follow-up review is pending.

Keep direct shared-basis construction and problems exceeding memory capacity separate. A useful future proposal should change the amount of work needed to construct a reusable factor, reduce the number of numerical kernel evaluations, or show a crossover on a broad size range. The [no-install driver inventory helper](https://github.com/14cole/20261028_GRIM/blob/83b888a7da84d2f5bd837e060b25a8b46f31745b/nvidia_check.py) was tested with stubs and on Linux only. Nothing ran on the desktop for this study.
