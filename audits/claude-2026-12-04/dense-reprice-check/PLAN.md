# Cross-check of Codex's certified-retry review (codex branch at a05b85d)

Written 2026-12-04 after reading Codex's REPORT.md and overlay source, before running anything and before opening the
result files in EVIDENCE.zip. Product: main at 5d39208 from a `git archive` export. Main stays unchanged.

Codex's claims that would change my recommendation ("integrate the per-mesh regrouped retry"):

1. On Codex's Linux host my per-mesh regrouped retry stalled a second time on the pentagon job I reported as recovered.
2. Repricing Dense on the stalled mesh (failed Compressed candidate removed, full grant, existing ranking) recovers the
   lost jobs on the original mesh, including strips that regrouping cannot recover.
3. My overlay's allowance is per mesh and degree, not per request as my plan said.

## Checks (same host as my study: 4 logical CPUs, 15 GiB container; one job at a time)

A. Repeat my own recovery: `cert.py ov_inner pentagon 500 GHz --budget 6 --recovery`, unchanged command.
   Pass = published and bit-identical to results/pent500_6_inner.npz of the earlier study.
   A second stall here means the recovery is not reproducible even on one host.
B. Codex's Dense-reprice overlay (their build_dense_subject.py, unmodified) at 6 GiB on the three jobs stock lost here:
   pentagon 500 GHz, strip +30 deg 382 GHz, strip 0 deg 382 GHz.
   Pass per job = published, quality gate and mesh certification passed, and TE/TM within 1e-9 of funded Dense on the
   same final mesh over 180 angles. References: my 13 GiB stock runs where the final mesh matches (pentagon, strip +30);
   a new 13 GiB run for the untilted strip.
C. Controls with the Dense-reprice overlay: chevron 410 GHz at 6 GiB and pentagon at 13 GiB (identical attempt list,
   bit-identical fields vs stock); nested pentagon 18 GHz and coated pentagon 120 GHz at 4 GiB (same refusal).
D. Read my own overlay against claim 3.

## Decision rule

- B passes on all three and C is clean: Dense repricing dominates on my fixtures; I withdraw "integrate the regrouped
  retry" in favour of Codex's ordering (Dense repricing first, regrouping kept as research).
- B fails on a job that regrouping recovered: both stay candidates; report which jobs each needs.
- A fails: my reported recovery is host- or run-dependent and cannot support integration by itself.
- Any control publishes a refused job or adds an attempt to a successful one: report as a defect in that overlay.

Not covered: Windows, macOS, a 32 GB desktop, grants above 13 GiB, the tile-accounting analysis (read only).
