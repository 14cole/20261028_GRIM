# How GHOST establishes a general performance improvement

[Dashboard](../../README.md) · [Current queue](../CYCLE.md) · [Numerical scorecard](SCORECARD.md) · [Linux panel](../tools/portfolio/README.md)

**Measure time and peak memory to a complete, physically defensible result across different workloads.** The 20–30% reduction in median end-to-end time is a research objective for the program. It is neither a measured gain nor a reason to accept lower accuracy.

## Before measurement

1. Pin solver trees, toolchain, candidate hash, methods, dates, workload manifest, size range, CPU and memory budgets, references and rules for failure. Describe why the mechanism should transfer across shapes. Record the base and candidate in the assignment or immutable follow-up.
2. Cover the [eight families](../tools/portfolio/README.md) with at least two geometrically distinct members each in the common screening panel. Only one airfoil member. Add a different transfer shape if the implementation was developed on either member. Give Claude an independent set of previously unseen shapes. Freeze their inputs before reporting candidate timing. Angles, rotations, frequencies, refinements and repeated trials of one outline do not increase the count of independent shapes.
3. Vary asymmetry, corners, slenderness, loss, magnetic response, high contrast, mixed interfaces, aspect ratio, disconnected components and proximity. Keep stress cases in a separate register with individual conclusions. Retain adverse results in both development and validation. Preserve literal vertices and contacts. Never route by filename, fixture index or a fitted answer.
4. Budget for a clean reference and an unchanged-path control. Include global and adaptive sizing, P1 and supported higher orders, cold and warmed operation where relevant. State any limitations explicitly. Use desktop Windows for reference performance, Linux for controlled comparisons and a separate mathematical review.

## Three levels of evidence

| Level | What to measure | What can be concluded |
|---|---|---|
| A · Screening | Fixed dense panel, three interleaved fresh-process pairs per case, complete VV and HH, mesh identity, direct RHS, all-row checks, total time, stages and peak RAM | Within this implementation, size range and host only |
| B · Scaling | Same families across sizes and a held-out family mix. Cover dense, transition and true hierarchical runs above the automatic cutoff, including 15k–30k where admitted. Compare operator cost, inverse rank, workspace, refusal, accuracy, recovery and retries. | Conditional benefits by actual solve path, capacity and regime |
| C · Program | Independent shapes and platform confirmation. Full application latency for single requests and short, long, mixed and uneven sweeps. Include the original 1–10 GHz airfoil once. Include two or more unfitted non-airfoil material sweeps at comparable cost. Measure cold launch, concurrency, idle time, commit, RSS, scratch, last-worker tail, failures and replay. | General claims only after the effect survives platform, geometry and workload changes |

Compare serial, current Automatic and explicit widths under the same total CPU and memory allowances. Separate planned from delivered execution. Check every frequency and polarization, including paths that stayed serial or did not activate. Use identical-mesh direct dense references at admitted sizes, with a stated independent substitute where dense does not fit. Retain analytical, mesh refinement, reciprocity, energy and null checks from the [scorecard](SCORECARD.md). All existing acceptance and resource limits apply. Results on a few sibling shapes or a single hardware configuration are scoped findings.

## Scoring and decisions

- Use the ratio of candidate to base for each adjacent pair. Report signed percent change, negative for improvements in time and memory. Take the median by case, then the median of cases in each family, then the median across families. Publish each layer, worst individual case, spread, win counts, and timing order. Also show total time for the specified workload separately. Keep different machines, sizes and regimes separate.
- Recalculate without airfoil, on the second members alone, and omitting each family in turn. If direction changes, label the effect workload-dependent. Report the actual sign and magnitude of any slowdown and RAM increase. Attribute trade-offs with measured stage data. A faster kernel alone does not establish a benefit for a full request.
- Require at least three matched pairs on each claimed case. Increase repetitions when noise competes with the effect. Show single trials as exploratory. Do not turn overlapping or noisy comparisons into a guaranteed saving. Preserve the first attempt, not just the best retry. Never add gains across separate studies.
- An invalid field, failed numerical or resource gate, missing coverage, unplanned fallback, partial sweep or inconsistent comparison needs disposition. Show the original attempts and block a clean general score until reconciled. No cherry-picking healthy rows. Keep numerical acceptance separate from a performance target.
- For a general development proposal, expect favorable family medians on a majority, favorable sensitivity checks, an explanation and resolution of material regressions, and evidence from levels B and C. Specialized correctness, safety and capacity fixes remain worthwhile when justified independently. Identify them as such. Preserve owner approval for production changes. No new user settings are implied.

## Required submission

Submit compact paired records, per-family table, computing environment, command recipe, exact pins, repeated-failure count, numerical maxima, limiting workload, omitted dimensions, disposition and an independent review link when available. Each role writes only its own records. Prefer existing exact evidence to duplicated work. The ledger is for data and decisions only.
