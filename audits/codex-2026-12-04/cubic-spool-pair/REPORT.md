# The original Dense spool check can see excess RSS on stock

The 382 GHz tilted conductor, 180 monostatic angles and 4.95 GiB grant followed the same original-mesh attempt order on stock 5d39208 and candidate 5726e79 on a single hosted Ubuntu Xeon 6973P-C runner. Both crossed the grant before the first original cubic Dense spool check, and both produced the same actual MemoryError there. No proposed Dense reprice ran on either tree. This establishes the overshoot on preexisting, already-admitted Dense without injected memory pressure.

| Measurement | Stock | Candidate |
| --- | ---: | ---: |
| Dense quote, GiB | 4.887316 | 4.887316 |
| RSS at original cubic Dense entry, GiB | 1.799042 | 1.984612 |
| External peak before the first live spool gate, GiB | 4.956360 | 5.140907 |
| Kernel process high water at that gate, GiB | 4.956181 | 5.140652 |
| Time above grant began before the gate, s | 30.045 | 30.424 |
| RSS at spool gate, GiB | 4.956257 | 5.084324 |
| Time charged until deliberate stop, s | 243.80 | 247.82 |

Both original cubic attempts had 14,556 unknowns and identical geometry/coordinate/connectivity digests. Each 14,556-square complex128 system matrix occupies 3.157215 GiB. The two external pre-gate peaks differ by 0.18455 GiB. Entry RSS differs by 0.18557 GiB. On stock, adding the size of a single matrix to entry RSS predicts the observed RSS at spool entry to within 256 bytes. This is evidence that the real late gate follows allocation of the full original matrix. This comparison did not establish the source of the extra entry RSS on the candidate.

A previous host passed with a 1.62419 GiB starting RSS and reached 4.79162 GiB at the gate. The earlier independent hosted refusal started at 1.95478 and reached 5.11201 GiB at its first original gate. Those were different machines and runs. They support a sensitivity to process state but cannot identify the cause of any particular retained pages.

The actual spool admission function ran unmodified on both trees. After it returned or raised, a study-only exception stopped the job. The refusal message was identical: `Dense disk residual workspace no longer fits the remaining solve RAM budget.` No field was sought or scored. Stock was first, candidate second. Subsequent controller fallback and larger later peaks are outside this experiment.

## Reproduction

Evidence branch `codex/ghost-original-cubic-spool-pair-2026-12-04` at `f5c9ca722fd4d62210ca6a3235458479b81fa39a`. Workflow run 47403384863, job 145287485223, artifact `paired-4p95`, id 15880180681, SHA-256 `0f1168dfc2ce4e763d7752a6d27dc61c7678067bdaf57db538baae8165f4e26a`. The source, predeclared protocol, resource monitor and artifact-generating commands are in `audits/codex-2026-12-04/cubic-spool-pair/` and `.github/workflows/cubic-spool-pair.yml`. Locally rescore the artifact with `python compare_entry.py stock results/stock product results/product`.
