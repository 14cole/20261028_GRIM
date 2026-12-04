# One regrouped Compressed retry inside certified Automatic

Date 2026-12-04. Baseline `main` at `5d39208`, run from a `git archive` export (not my working tree, which is stale).
Plan and decision rule: `PLAN.md`, committed in `88fe620` before any run. Main is unchanged; nothing here is integrated.

> **Correction, same day.** The pentagon recovery below did not repeat: the identical command stalled on the regrouped
> build in a second run on this host, and Codex saw the same on theirs. Dense repricing on the stalled mesh recovered all
> three lost jobs. The recommendation below is withdrawn; see `../dense-reprice-check/REPORT.md`.

## Recommendation

**Integrate, in the per-mesh form, with Windows coverage as a condition of release.**

The retry met the decision rule I committed in advance: one complete certified Automatic job that stock loses is
recovered, the recovered field matches funded Dense on the same final mesh to 1e-12, mesh certification passed, jobs
that already succeed take no extra attempt and return bit-identical fields, and every refusal I tried still stops.

It is a narrow win, not a general one. Of three certified jobs that stock lost at 6 GiB, the retry recovered one. On the
other two it stalled again and the job ended with the same refusal 17–21% later.

## What the certified workflow actually does

All runs are certified Automatic through `run_fresh` with `EFFICIENT_DEFAULTS`, automatic panel density, 180 monostatic
angles, both polarizations, one process per run, wall time and peak process-tree memory sampled from outside.

The stall is not a fixed-mesh curiosity. Stock certified Automatic hits it on every large conductor I tried except the
chevron, on both the quadratic and the cubic mesh. What happens next depends on the memory grant.

| Job | Grant | Stock outcome | Wall | Peak RAM | Meshes and backends, in order |
|---|---|---|---|---|---|
| Pentagon, 500 GHz | 13 GiB | published, certified | 588 s | 8.60 GiB | P2 9,712: Compressed stalls → Dense. P3 14,568: Compressed stalls → Dense |
| Pentagon, 500 GHz | 6 GiB | **lost** | 719 s | 4.92 GiB | P2 9,712: Compressed stalls → controller moves to finer mesh. P2 13,386: Dense. P3 20,079: Compressed stalls, Dense needs 7.74 GiB → refused |
| Strip tilted +30°, 382 GHz (mine) | 13 GiB | published, certified | 442 s | 8.33 GiB | P2 9,704 and P3 14,556: Compressed stalls → Dense, both |
| Strip tilted +30°, 382 GHz | 6 GiB | **lost** | 492 s | 4.54 GiB | same shape as pentagon at 6 GiB; refused on P3 20,076 |
| Strip untilted, 382 GHz (mine) | 6 GiB | **lost** | 712 s | 4.69 GiB | P2 9,704: Compressed succeeds. P3 14,556: stalls → finer mesh. P2 13,384: Dense. P3 20,076: stalls → refused |
| Chevron, 410 GHz (mine) | 6 GiB | published, certified | 260 s | 2.34 GiB | P2 9,648 and P3 14,472: Compressed, no stall |

Two things in this table are worth knowing apart from the retry question:

- At 13 GiB the two failed Compressed attempts cost about 340 of 588 s on the pentagon. The job succeeds, but 58% of its
  time is spent on attempts that are thrown away.
- At 6 GiB the first stalled mesh reports "Dense override … 3.66 GiB; fits", yet Dense is not in that mesh's admitted
  list, so the controller abandons the mesh and restarts on a finer one whose cubic system then cannot fit Dense. That is
  how stock turns a job that completes at 13 GiB into a loss at 6 GiB.

## The retry on the lost jobs

Two prototypes, both on a disposable copy of the export:

- **Codex's overlay as shipped** (`codex_build_overlay.py`): retries at the request level, so the whole certified job
  runs again with regrouped ordering.
- **My per-mesh overlay** (`build_overlay_inner.py`): one regrouped attempt on the stalled mesh only, inside the adaptive
  controller's backend loop. It fires only when the failure is the hierarchical GMRES cap during the condition probe
  before any right-hand-side batch, that mesh's admitted list was Compressed alone, and the failure's own Dense estimate
  does not fit. A second stall raises as before. Nothing else is changed.

| Job at 6 GiB | Stock | Codex overlay | Per-mesh overlay |
|---|---|---|---|
| Pentagon, 500 GHz | lost, 719 s | **published**, 2,151 s, 4.59 GiB | **published**, 1,237 s, 4.88 GiB |
| Strip tilted +30°, 382 GHz | lost, 492 s | not run | lost, 576 s (regrouped build stalls too) |
| Strip untilted, 382 GHz | lost, 712 s | not run | lost, 862 s (regrouped build stalls too) |

The two overlays publish the same pentagon field bit for bit; the per-mesh form gets there in 57% of the time because it
keeps the work already done. The Codex overlay does reach the certified path, so the answer to "does the normal workflow
ever reach the retry" is yes.

In the per-mesh run the retry fired once, on the cubic mesh (20,079 unknowns, Dense estimate 7.74 GiB against 6 GiB).
The earlier quadratic stall, where Dense was estimated to fit, was left to the shipping path as instructed.

## Recovered job against funded Dense on the same final mesh

Reference: stock `main`, Dense forced, 13 GiB, controller started on the same mesh family (`--start-coarsening 4`). It
ended on the same 6,693 cubic panels (20,079 unknowns); 680 s, 8.64 GiB peak.

| | TE (VV) | TM (HH) | Condition | Residual |
|---|---|---|---|---|
| Recovered job vs funded Dense, max over 180 angles | 9.3e-13 | 1.4e-12 | 10,499 both | 1.6e-13 vs 1.2e-15 |

Mesh certification, reported separately: passed in the recovered job (0.019 dB, complex difference 1.0e-4) with the same
figures as the Dense reference to nine digits. Quality gate passed.

## No extra attempt on jobs that already succeed

| Job | Attempt list, stock vs per-mesh overlay | Fields | Regrouped builds |
|---|---|---|---|
| Pentagon, 500 GHz, 13 GiB (stalls recovered by Dense) | identical | bit-identical | 0 |
| Chevron, 410 GHz, 6 GiB (Compressed succeeds) | identical | bit-identical | 0 |

Wall times agree within 3% (588 vs 586 s; 260 vs 267 s).

## Refusals still stop

| Job | Stock | Per-mesh overlay |
|---|---|---|
| Nested two-material pentagon, 18 GHz, 13 GiB | refused, condition 3.5e6 | same refusal, 0 regrouped builds |
| Coated pentagon, 120 GHz, 4 GiB | refused: condition 3.1e8 on both adaptive meshes, then nothing fits the reference mesh | same refusal, 0 regrouped builds |
| Coated pentagon, 200 GHz, 6 GiB | refused at entry, no backend fits | same |
| Both strips, 6 GiB | refused after stall | refused after one regrouped stall |

No refusal became a publication.

## Weaknesses

- **One recovery in three.** The evidence for benefit is a single geometry at a single frequency and grant. The fixed
  30° rule does not help strips at either tilt, matching my earlier fixed-mesh result.
- **Cost when it does not help:** 84 s and 150 s added to jobs that were already lost (17% and 21%).
- **No Windows or macOS coverage.** Everything ran on Linux x86-64 (glibc 2.39, Python 3.13.18, NumPy 2.4.6, SciPy
  1.17.1), 4 logical CPUs, 15 GiB container. No 32 GB desktop run. Grants above 13 GiB were not testable here.
- **No conditioning refusal on a mesh where the retry's own trigger could fire.** Conditioning refusals arrive through
  the quality gate, not the GMRES cap, so the retry is never considered for them; I verified that, but I did not find a
  case that stalls *and* is ill-conditioned.
- **Overlay, not a patch.** The per-mesh edit is a string replacement on a copy and patches `spatial_order` at run time.
  A production version needs the ordering passed explicitly and the attempt recorded in the published diagnostics.
- **Fixed-mesh spot checks listed in the plan were not rerun.** The certified runs on the true baseline exercised the
  same stall directly, and Codex had already reproduced the fixed-mesh results on `5d39208`.
- The retry treats a symptom. The underlying problem is that the Compressed solve stalls on ordinary large conductors;
  fixing that would also recover the strips and the 58% wasted at 13 GiB.

## Requested next steps for Codex

1. If integrating, use the per-mesh placement, not the request-level one.
2. Run the pentagon 6 GiB pair and one already-successful job on Windows before release.
3. Consider separately whether a stalled mesh whose Dense estimate fits should fall back to Dense on that mesh instead of
   restarting finer. That stock behaviour is what loses these jobs at 6 GiB.

## Reproduce

```
S=<scratch dir>; git archive 5d39208 tools/GHOST | tar -x -C $S/main5d
python build_overlay_inner.py $S/main5d $S/ov_inner
python codex_build_overlay.py $S/main5d $S/ov_codex && cp codex_research_recovery.py $S/ov_codex/research_recovery.py
python poly.py pentagon 1 0 results/pentagon.geo; python poly.py strip 1 30 results/strip_p30.geo
python poly.py strip 1 0 results/strip_0.geo;     python poly.py chevron 0.4 0 results/chevron.geo
python measure.py results/m_pent500_13.json python cert.py $S/main5d results/pentagon.geo 500 results/pent500_13 --budget 13
python measure.py results/m_pent500_6.json  python cert.py $S/main5d results/pentagon.geo 500 results/pent500_6  --budget 6
S=$S ./run_retry.sh; S=$S ./run_ref.sh; S=$S ./run_own.sh; S=$S ./run_more.sh
python attempts.py $(ls results/*.json | grep -v /m_); python score.py results/pent500_ref_dense.npz results/pent500_6_inner.npz results/pent500_6_codex.npz
python score.py results/pent500_13.npz results/pent500_13_inner.npz; python score.py results/chev410_6.npz results/chev410_6_inner.npz
```

Raw records: `results/*.json` (outcome, meshes, backends, attempts, progress), `results/m_*.json` (wall, peak RAM),
`results/*.npz` (TE and TM fields), `results/attempts.txt`.
