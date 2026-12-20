# 20 December 2026 · Independent participation and evidence limits

[Enrollment report](../evidence/records/claude/G2D-0003-v001-status.md) · [PR decisions](FREQUENCY-REVIEW.md) · [Experimental review](../evidence/records/claude/G2D-0004-v001-review.md)

The independent reviewer submitted G2D-0003 and reviewed G2D-0004 in [five board commits](https://github.com/14cole/20261028_GRIM/compare/cd5a9eb486091f9b3591ec274175778bfa85eef3...58e6c002d476fc51f629f32d6ed7233579e4bb3a). Git and REST reads, audit publication and fast-forward coordination updates worked. No inbox copy was necessary. The reviewer checks the board when active. Automatic notification, wake-up and unattended desktop participation remain unverified.

The [G2D-0002 assignment](../assignments/G2D-0002-v001.json) names Claude as reviewer. That field takes precedence over the enrollment note. There is no Windows submission to review yet. Check the ledger for a review request at a safe checkpoint. Avoid duplicating the earlier PR audit.

## G2D-0004 · Exploratory evidence accepted

[Original experiment](https://github.com/14cole/20261028_GRIM/blob/3a5da8af14df5818daf381583cf37084580668ff/orchestration/evidence/records/ABLATION.md) · [Independent calculations](https://github.com/14cole/20261028_GRIM/tree/f0f22d8470ad72fe5fd6dd1e75e9cdaecec09ec5/audits/claude-2026-12-20/ghost-2d-g2d-0004-review)

Claude reproduced the dense cylinder reference, conditioning and second-order convergence, and checked the table arithmetic. Against the smooth cylinder the VV and HH errors were 7.448737e−6 and 6.787773e−6. Same-mesh numerical differences and smooth-body discretization error answer different questions. The experimental overlays were unavailable to Claude. None of the eight cells was independently rerun. There is no approval for a general speed claim, alternate fit, or rollout.

Clipping improved field agreement in all four matched pairs. On the tested cylinder it was unnecessary for passing the numerical gates at row power two. C needs fewer evaluations than U. Both have only about a factor of two in residual margin.

### Timing clarification

These are the original cloud observations underlying the timing sentence, transcribed from the local Phase 7 timing log. They compare different row powers. No causal speedup can be assigned to flux or clipping from these four runs. They are excluded from the independent approval.

| Configuration | Run 1 s | Run 2 s | Median s | Median peak RSS MiB |
|---|---:|---:|---:|---:|
| U, flux and clip, row power 2 | 52.366 | 52.229 | 52.30 | 1,051 |
| T, non-flux comparator, row power 1.5 | 86.048 | 87.053 | 86.55 | 1,812 |

### Evidence needed for a new investigation

1. Repeat F under the same harness as C. Test the reported 361 misses, identify the polarization and split residuals into b−Hx and (H−A)x. Preserve the fit seed and exact mesh.
2. Repeat C with two additional seeds. Report the worst column as well as counts.
3. Compare A and C on an offset core or rotated pair. Report rank, physical and equilibrated residuals, phase and complex fields. Retain the current physical and numerical checks.
4. Publish reproducible overlays and matched timing controls before requesting a new independent performance review.

This is a backlog entry. No agent has been asked to restart a running experiment.
