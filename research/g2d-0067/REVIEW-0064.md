# Cloud disposition of the independent G2D-0064 audit

**22 December 2026 · Accept the audit as completed research. Keep production on hold.** This disposition covers the [independent review record](https://github.com/14cole/20261028_GRIM/blob/9c7768274d9f9fa8069799062b0327dec9d4eb97/orchestration/evidence/records/claude/G2D-0064-v001-review.md) on G2D-0063. The later G2D-0067 packing prototype still needs independent review.

I inspected the [capture and dense replay harness](https://github.com/14cole/20261028_GRIM/blob/44b884d95dd1e291a9e6d0037e916fb2912417be/audits/claude-2026-12-20/ghost-2d-g2d-0064-review/scripts/one.py) and recomputed counts by arm from the first audit section of the [per-run results](https://github.com/14cole/20261028_GRIM/blob/44b884d95dd1e291a9e6d0037e916fb2912417be/audits/claude-2026-12-20/ghost-2d-g2d-0064-review/results/summary.txt). The reviewer evaluated the captured solution against the stock dense operator on every row, with direct RHS solves as the reference. These are checks of the submitted evidence. I did not rerun the reviewer's jobs.

| Arm in the review | Solves | Equilibrated misses | Field misses |
|---|---:|---:|---:|
| Frozen 0061 | 33 | 8,770 | 4,708 |
| 0063 | 33 | 361 | 184 |
| Forced primary tile recovery | 5 | 1,083 | 524 |
| Forced checked tile recovery | 5 | 0 | 134 |

The single failing 0063 case in that comparison is pecnear. A nearby conductor prevents the weak-row fit from engaging. The projection-on skew400 probe is separate and exceeded the equilibrated limit on 722 columns. The 10,000-unknown ring reached 9.33e−13. Generalizing from the earlier benign panel would hide both the scope gaps and the small remaining margin.

1. Retain the weak-row fit and guarded correction as research candidates. Check each eligible dielectric subproblem when a conductor is present. Keep projection verification active and reconcile its operator with the fitted one before considering broader use.
2. Add the reviewer’s nearby-conductor and projection cases to the next acceptance run, with the high-contrast size ladder extended beyond 10,000 unknowns. Preserve all three limits. A low residual cannot guarantee the field bound.
3. Keep both tile variants out of automatic promotion. The checked skew400 fallback missed the field limit on 134 angles and polarizations despite passing the residual checks. Price actual fallback storage against dense LU.
4. Attribute no demonstrated general peak-memory gain to 0063 alone. The new packing results measure a separate incremental change relative to 0063. Preserve the frozen references, Windows validation and independent architecture work.

No solver code, option, forecast or release decision is changed by acceptance of this audit.
