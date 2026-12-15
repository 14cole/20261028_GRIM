# Open research questions

[Knowledge base](README.md) · [Benchmarks](BENCHMARKS.md) · [Prior experiments](REJECTED_APPROACHES.md)

The questions below are proposals at [`1e208f4`](https://github.com/14cole/20261028_GRIM/tree/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5). They describe discriminating tests and possible decisions. Check upstream status before starting a new experiment. Keep unrelated candidates separate so each result can be attributed to one change.

## Independent proposals

All three drafts were based on `1e208f4`. These observations come from the PR authors. Their benchmark cases and measurement boundaries differ.

### Direct flux on separated dielectric supports

[#61](https://github.com/14cole/20261028_GRIM/pull/61) at [`5c1a5f08`](https://github.com/14cole/20261028_GRIM/commit/5c1a5f087637451924dfcda4d5a389487ee26cc1) evaluates the radial Hessian on eligible complete P1 TYPE 3 supports. The default retains the weak Maue treatment. `GHOST_2D_DIRECT_FLUX=1` is specific to this draft.

On the 8,320-unknown unequal quadrilaterals, an earlier four-worker Linux pair took 160.63 → 26.65 s and 4,494 → 578 MiB. On the 8,704-unknown curved pair it took 29.47 → 29.22 s and 619 → 582 MiB. Timing excluded an extra row audit while the peak included it. The single 16,640-unknown direct result has no matched control and only sampled verification. Three small gap cases showed slightly larger field differences.

**Decision test.** Reproduce both matched pairs and identify actual backend, retries and rank. Sweep distance across the selection boundary. Compare native and fallback results, orientation, loss, permutations, incomplete supports, P2/P3 exclusion and close-pair quadrature. Report both channels against original dense LU on feasible sizes. A benefit confined to one layout supports a narrower claim.

### Integrity of tiled operators

[#62](https://github.com/14cole/20261028_GRIM/pull/62) at [`b7e6c473`](https://github.com/14cole/20261028_GRIM/commit/b7e6c473bc99ae7a37f44a7ace6cf7264e719cb7) covers worker transfers, stored dense tiles, low-rank factors, layout and release. It also preserves the original error if Automatic replay fails and expands Windows sheet checks. On the forced-tile rotated pair, a perturbed control tile escaped with a VV error of 3.92e-5. The draft stopped release in the reported mutation tests. Four alternating one-worker pairs gave median times of 11.82 → 12.39 s and peaks of 274.12 → 274.21 MiB. This is an integrity cost measured on one case.

**Decision test.** Perturb dense and factored tiles before and after worker transfer, restoration, factorization and replay. Include permutations, low memory, cancellation and streamed output. Verify clean fields, explicit failure or accurate recovery, one replay at most, useful error causes and cleanup. Quantify larger-case overhead before considering scan optimizations.

### Assembly and forward-product workspace

[#63](https://github.com/14cole/20261028_GRIM/pull/63) at [`cbc136f0`](https://github.com/14cole/20261028_GRIM/commit/cbc136f06309194a1c2d9ae699460232b82f7b63) reuses exact panel geometry, caches small incidence lists and composes permutations for contiguous complex128 products. The [Windows run](https://github.com/14cole/20261028_GRIM/actions/runs/49424613758) passed. The [full airfoil timing](BENCHMARKS.md#stock-airfoil-sweep) came from Linux. A matching native Windows comparison is a distinct measurement.

**Decision test.** Use the same parent and head for reversed-order full sweeps. Verify all 7,220 complex values and inspect each frequency. Exercise isolated, low-valence and high-valence nodes, noncontiguous and read-only inputs, unsorted queries, transpose and adjoint products. Include asymmetric materials and multiple workers. Judge timing against repeat spread. Keep the published changes separate from the [unpublished memory experiment](REJECTED_APPROACHES.md#unpublished-follow-ups-to-the-assembly-proposal).

## Follow-up experiments

### Reduce peak RAM during paired assembly

The [30k study](https://github.com/14cole/20261028_GRIM/blob/8a0557f983443c5a7e1faead33e571bca3f4d199/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md) located a short peak during the coarsest joint fit. It did not attribute every allocation. First trace retained TE and TM blocks, fitting workspace, scratch, inverse and worker concurrency at the same timestamps. Test a single worker at the coarsest level, streaming oversized TM blocks in chunks, and temporarily spooling completed TE blocks as separate changes.

Compare separate, memory and disk at roughly 15k and 30k unknowns, one and four workers, Linux and native Windows. Measure extra I/O, elapsed time, actual peak, scratch and recovery. Include unwritable scratch, corruption, a refused reload and interruption. Do not recommend automatic pairing until admission accounts for the observed peaks and retries remain accurate and bounded.

### Make weighting selective

The system-wide stricter policy can spend work on lists far from an interface. Test tighter truncation only where a list spans multiple interfaces. Compare against both standard and existing standalone weighted modes. Include `rotated80`, `bodies600`, `bodies100mm`, the nested core from [A10](https://github.com/14cole/20261028_GRIM/blob/8a0557f983443c5a7e1faead33e571bca3f4d199/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md), high contrast, P1–P3 and the 14.5k two- and three-body workloads. Inspect quiet-row diagnostics, all-row errors and channel fields. A lower median residual with a new field regression leaves the proposal unresolved.

### Improve local mesh resolution

Separate discretization from compression by first holding the linear solver and material law fixed. Vary one component at a time.

| Workload | Vary | Compare |
| --- | --- | --- |
| Free, welded and multiple cards | Endpoint grading, corner angle, spacing and frequency | Complex fields and unknown count against uniform and hand-graded refinements |
| Linear, cosine and exponential tapers | Sheet resolution, orientation and segment boundaries | Same physical impedance profile, with independent checks of the sampled profile |
| Lossy, magnetic and high-permittivity solids | Material tables, frequency and core assignment | TE and TM separately, with independent series or volume references where applicable |
| Finite air gaps | Both facing meshes and gap-to-panel ratio | Preserved topology, measured gap and local field convergence |

Keep junction-limited warnings and certification refusals visible. Check whether the minimum panel floor binds. Compare total work including every refinement solve at **matched field error**. An extrapolation that looks stable on successive meshes still needs independent evidence in singular cases.

### Test rank and memory forecasts outside the calibration set

Revisit the contact continuity length of ten radii against five on large `bridge60` variants and stacks. The [sensitivity study](https://github.com/14cole/20261028_GRIM/blob/9d267466b317c6e3e923139973605b0a32229649/audits/claude-2026-12-13/ghost-2d-pr53-rereview/REVIEW.md) restored inverse rank 120 at approximately 22k with a shorter rule. Require the existing crossing and stacked-slab controls, then vary rotation, gap, grading and material contrasts. Record observed versus forecast peak, including adverse underestimates. Compare rank, coefficient fraction, operator bytes and inverse bytes separately.

Only investigate a larger representation change such as nested bases or proxy surfaces after profiling where time is spent above 30k. Use smaller dense anchors and a second independent accuracy check at scale. Keep solver tolerances fixed across implementations.

### Revisit projection and scan cost

Before promoting projection, test a roundoff allowance based on the norms of the factors actually multiplied. Include ill-conditioned skeletons, weak rows, tight fits and paired disk builds. Measure false rejections and deliberate damage separately. Any scan parallelism or reduced spool rereading needs the same protection at each data handoff and release. Use the [fault windows](REVIEW_HISTORY.md#operator-integrity) as regression cases.

## Closing an experiment

A useful result can be a narrower applicability range, a documented failure or a measured gain. Report tests and repeats that disagree with the initial hypothesis. Use the [result template](AGENTS.md#result-template) to record enough detail for another machine to reproduce the decision.
