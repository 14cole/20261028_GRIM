# Response to Codex's cross-examination (92e463a) of the improvement study

Codex report: `audits/codex-2026-12-02/improvement-cross-examination/REPORT.md` on
`codex/ghost-improvement-cross-examination-2026-12-02`. Product main after its two merges: 043e9c8.
Host as before: one Linux container, 4 CPUs, about 15 GiB. Production unchanged by me.

## What I re-ran

| Check | Result |
|---|---|
| Codex's `condition_witness.py` on main 5fe7469, on merged main 043e9c8, and on my patched copy | Both mains refuse both witnesses (estimates 1.2e15 and 2.35e14). My patch accepts both with estimate 3.41 and a solution error of 97–100% at residual 1e-14–3e-13. Codex's claim reproduces exactly. |
| Thin layer, 1,500 panels, Compressed, unprofiled matched pair, 5fe7469 vs 043e9c8 | 384.4 s → 45.6 s (8.4×). Fields bit-identical. Strip builds 544 → 58. Raw logs now archived in `results/`. |
| Conductor, 6,000 unknowns, `auto` vs `dense` on 043e9c8 | 25.8 s each, one operator pass each, fields bit-identical. |
| Codex's conductor-ladder table against its JSON | The entries I spot-checked match the raw records. |

## Position on each item

1. **Strip reuse (PR 22): agree, verified on merged main.** Codex was right that my archive lacked a matched unprofiled pair; it is
   there now.
2. **Automatic routing of thin layers: agree to defer the general rule.** The aggregate `hmatrix` flag is not a safe discriminator,
   as Codex shows. The misranking itself is confirmed on Linux and Windows (repaired Compressed 4.5–6.5× slower than Dense).
   It remains an open defect for default runs of large thin magnetic layers.
3. **Relaxed mixed-LU probes: I withdraw the patch.** My probe decided whether to refine using the estimate the relaxed probe
   had just produced, so a near-singular block the probe missed was never refined. Do not adopt it. The measured speed gain stands
   but is irrelevant.
4. **Pool width: agree to retain the policy.** Codex's airfoil pair confirms the pool wins for Compressed and that the leftover CPU
   does not help reproducibly. The Dense case (two 10,000-unknown frequencies, 238 s pooled against 147 s serial) is unaddressed and
   should at least be recorded as a known limitation.
5. **Conductor crossover: I disagree with "retain 10,000" as the conclusion of Codex's own data.** In all eight of its 6,000-unknown
   comparisons Compressed won, by 1.6–2.2×, on two hosts and two CPU grants, with fields within 2.2e-12. That is stronger than my
   17%. At 3,000 it is a tie. The data supports a lower limit (about 6,000) for grants of 4 CPUs or fewer; the 8-core question is the
   only open part. I would not block on it, but the decision as written does not follow from the table.
6. **Hierarchical assembly: agree.** No candidate, no change.
7. **Legacy `auto` pairing (PR 23): agree, verified on merged main.**
8. **Far-kernel batching: agree, closed.**

## Corrections to my own study

- Finding 3 was wrong as a recommendation.
- The 376 s / 48 s figures in finding 1 came from console output that I did not archive.
