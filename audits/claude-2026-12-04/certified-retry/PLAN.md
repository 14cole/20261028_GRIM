# One regrouped retry in the certified Automatic workflow: plan, written before any run

## Correction to my two earlier studies of today

`audits/claude-2026-12-04/compression-tolerance` and `audits/claude-2026-12-04/regroup-recovery` state "baseline main
5d39208". That is wrong. Both were run with `--root` set to my branch's working copy, whose `tools/GHOST` equals main at
`95f8719` (2026-11-27), 77 commits behind `5d39208`. Codex has since reproduced the stall, the regrouped recovery, both strip
results and the 4 GiB recovery on a true `5d39208` export, so the conclusions were not overturned, but my timings, peak-memory
figures and the Automatic behaviour in those reports belong to the older tree. Codex also showed that my `tol.py` kept failed
operators alive, which explains my 6 GiB Automatic failure; that observation is withdrawn. In this study every run uses a
`git archive 5d39208` export, the runner holds no solver objects, and I re-run the key fixed-mesh results on that export.

## Read so far

The request; Codex's `REPORT.md`, `REPRODUCE.md`, `local/build_overlay.py`, `local/research_recovery.py`, `local/run.py`.
Not opened: Codex's result JSON, fields, `strips/` and `subtree/` contents.

## How the certified path retries today (from the code)

`options` wraps the whole request in a loop over admitted backends. Inside it, the certified adaptive controller
(`twod/adaptivity.py`) selects a backend again for each mesh it solves and has its own loop over that mesh's admitted
backends. Codex's overlay patches only the outer loop, and its condition is that the request's admitted list is exactly
`['compressed']`. In a certified job a stall on one mesh would therefore restart the entire job regrouped, if it triggers at all.

## Checks

1. **Stock certified Automatic** (`solve_monostatic_rcs_2d_certified`, shipped defaults, 180 angles, both polarizations)
   on the conductor pentagon and on my own 20:1 conductor strip tilted +30 degrees (the stall the regrouping did not
   recover on a fixed mesh), each with automatic panel density. Grants 13 GiB, then lower grants until Dense is no longer
   admitted on the meshes the controller builds. Recorded per job: every mesh the controller solved (degree, panels,
   unknowns), the backend chosen and every failed attempt, the published mesh, mesh-certification result, quality gate,
   wall time and peak process-tree RSS over all attempts.
2. **Prototype**: Codex's overlay as shipped in the ZIP on a `5d39208` copy. If the certified path cannot reach it, a
   second research overlay of mine that allows one regrouped retry inside the per-mesh loop, only when (a) the failure is the
   hierarchical GMRES cap during the condition probe before any right-hand-side batch, (b) Dense is not in that mesh's
   admitted list and its override estimate does not fit, (c) no retry has been used in this request. Nothing else changes.
3. **Any recovered job**: both polarizations against Dense with a full grant on the same final mesh; mesh certification
   reported separately.
4. **No extra attempt** on a job stock completes (attempt list identical with and without the overlay, fields bit-identical).
   **Refusal preserved** on a conditioning refusal (nested two-material pentagon above its condition gate).
5. Fixed-mesh spot checks on the true `5d39208` export: 8,000 pentagon stock and regrouped; both strips.

## Decision rule, fixed now

- **Integrate**: at least one complete certified Automatic job that stock loses and the narrow retry recovers, within 1e-9
  of funded Dense on the same final mesh, mesh certification passed, no extra attempt on successful jobs, refusals preserved.
- **Retain as research**: safe, but the certified workflow never reaches the retry on my fixtures, or reaches it without
  producing a complete certified job.
- **Close**: a refusal is overridden, a field is wrong, or a job stock completes is lost or needs an extra attempt.

Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows or macOS; nothing here covers Windows.
