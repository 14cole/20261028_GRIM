# G2D-0010 · Independent review of direct flux on nested interfaces

Reviewer: claude. Reviewed source: `orchestration/evidence/records/cloud/G2D-0010-v001-controls.md` at commit 87ec7be197b733373aec13561f875b303346ca1e and the kit at commit 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14 (`benchmarks/ghost-2d-interface-controls-9031e3af/`). Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record. The counterexample is real and is stronger than reported.** "Keep the method in research" is the right conclusion. With the overlays published I re-executed the compressed cells for the first time: 22 cells on six meshes, each compared with my own dense reference computed on unmodified main from my own geometry. At core permittivity 400 I found no mesh where direct flux is both cheap and inside the 1e-10 field criterion with margin.

## How this was checked

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one thread per process, shared host (times are descriptive). Overlay digests match the record (adc9357c…, 2576b112…). I read the overlays and all kit scripts before use, applied 01 then 06 to a disposable worktree of 9031e3af, and drove the kit's single-trial script from my own launcher so that seeds and side counts could be varied. Field errors below are against my dense reference, not the kit's; the two dense references agree to 6e-13 or better on every mesh. Residual audits are the kit's full-row dense audit. Scripts and per-cell CSV: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0008v2-0010-review/`.

## 1. The recorded cells reproduce

| Cell | Quantity | Recorded | Mine |
|---|---|---:|---:|
| mid C, seed 28 | HH field error | 1.212e-10 | 1.209e-10 |
| | HH samples over 1e-10 | 43, peak at 345° | 43, peak at 345° |
| | rank, requests | 47, 19.95 M | 47, 19.95 M |
| mid A, seed 28 | worst field | 1.95e-11 | 1.95e-11 |
| slim A / C, seed 28 | worst field | 7.36e-12 / 5.76e-12 | 7.36e-12 / 5.75e-12 |
| hi C, seed 28 | field, rank, requests | 3.43e-12, 298, 100.55 M | 3.55e-12, 298, 100.55 M |
| hi A | outcome | rejected | rejected (retained correction failed its checks) |
| all | condition estimates | 803,345; 950,856; 264,128 | identical to 10 digits or more |

## 2. Seed sensitivity at 9,216 unknowns

| Fit seed | Method | HH field error | HH samples over 1e-10 | Equilibrated residual |
|---:|---|---:|---:|---:|
| 28 | C | 1.21e-10 | 43 | 5.7e-13 |
| 29 | C | 4.30e-11 | 0 | 5.5e-13 |
| 30 | C | 1.14e-10 | 46 | 5.7e-13 |
| 31 | C | 1.59e-10 | 71 | 5.7e-13 |
| 32 | C | 2.03e-10 | 160 | 5.8e-13 |
| 28 | A | 9.8e-12 | 0 | 2.9e-13 |
| 29 | A | 6.6e-12 | 0 | 2.7e-13 |

Four of five seeds fail. Seed 28 is not unlucky; seed 29 is the lucky one. The VV channel passes on every seed (at most 1.2e-11).

## 3. Mesh sensitivity, same body, seed 28

| Sides per loop | Unknowns | A outcome | C HH field | C over 1e-10 | C rank | C requests M | C lists stored dense or by SVD |
|---:|---:|---|---:|---:|---:|---:|---:|
| 2,048 | 8,192 | pass, 5.0e-11 | 1.68e-10 | 94 | 49 | 20.3 | 0 of 56 |
| 2,208 | 8,832 | **rejected** | 1.95e-12 | 0 | 253 | 89.9 | 26 of 92 |
| 2,304 | 9,216 | pass, 1.9e-11 | 1.21e-10 | 43 | 47 | 20.0 | 0 of 112 |
| 2,352 | 9,408 | pass, 2.3e-11 | 7.98e-11 | 0 | 47 | 20.6 | 0 of 112 |
| 2,400 | 9,600 | **rejected** | 3.55e-12 | 0 | 298 | 100.6 | 6 of 111 |

At 2,352 sides a second seed gives 8.58e-11, so that mesh passes with a margin of about 1.2. At 2,208 and 2,400 a second seed gives the same expensive, accurate behaviour.

Reading of this table:

- **The hi mesh is not an anomaly.** The same jump appears at 2,208 sides, which is coarser than mid. Two of five meshes are expensive.
- **Cheap and accurate do not coincide.** When every interaction list compresses (rank 47 to 49, about 20 M requests) the HH error is 0.8e-10 to 1.7e-10. When the error is 2e-12 to 4e-12, it is because lists fell back to dense or SVD storage and the cell evaluated more coefficients than the full matrix contains (coefficient fraction 1.09 and 1.15).
- **The answer to "where do the extra requests come from"** is in the kit's own operator statistics: dense and SVD interaction lists. I did not trace which blocks or why the fit refuses them on those two meshes; the side counts involved (2,208 and 2,400 against 2,048, 2,304, 2,352) show no simple pattern, and my first guess, alignment with powers of two, is contradicted by 2,352.
- **A is refused on exactly the two meshes where C is expensive.** That suggests one mesh-dependent cause behind both, probably in how the cluster tree splits the loops. This is an inference from five meshes.

## 4. The residual checks do not protect the field criterion here

Every C cell above passes the physical and equilibrated 1e-12 checks on all 722 columns, with HH operator contributions of only 0.9e-13 to 1.5e-13, and still misses 1e-10 in the HH field on up to 160 angles. The ratio of field error to backward error is about 1,000, which a condition estimate of 8e5 permits. The residual value also does not rank the seeds: seed 29 (pass) and seed 32 (160 misses) have the same residual. For this class of problem the field audit against dense is the only check that sees the defect, and no sampled production check would.

## 5. Size of the miss in physical terms

Dense refinement of the same body (1,152 and 2,304 sides, second order assumed from the lo and slim series, where I measured ratios of 3.98 to 4.00): polygon error at 2,304 sides is about 1.6e-5 VV and 2.6e-4 HH of channel peak. The 1.2e-10 miss is two million times smaller than the discretisation error and is 8.6e-9 dB by the record. It has no physical consequence for this mesh. It is still a breach of the unchanged 1e-10 audit criterion, and I am not suggesting the criterion move. The point is only that "fails the numerical audit" and "gives a wrong RCS" are different statements, and the first is the one established.

For slim the polygon error at 1,536 sides is about 1.9e-5 VV and 2.9e-5 HH, deepest sample −19 dB.

## 6. The 2:1 core

| Fit seed | Method | Worst field | Rank | Requests M | Retained MiB |
|---:|---|---:|---:|---:|---:|
| 28 | A | 7.36e-12 | 85 | 14.58 | 323 |
| 28 | C | 5.75e-12 | 43 | 13.25 | 313 |
| 29 | C | 1.02e-11 | 43 | 13.07 | 313 |
| 30 | C | 1.38e-11 | 43 | 13.02 | 313 |

The recorded "peak field error fell from 7.36e-12 to 5.76e-12" is seed noise; on two other seeds C is worse than A. All pass with a margin of 7 or more. The saving is 3 % storage and 9 to 11 % requests. "Modest" is accurate.

## 7. What I retract or correct from my earlier reviews

- G2D-0007 review, suggested next evidence 1: I wrote that the high-contrast body near 2,400 sides should pass the condition check. It does (950,856). But the condition estimate is not proportional to the side count on this body: 712,100; 769,122; 803,345; 941,954; 950,856; 1,015,627 at 2,048 to 2,560 sides, with a 17 % step between 2,304 and 2,352. My linear statement was too simple.
- G2D-0007 review, point 5: "no demonstrated saving on an admissible non-circular case" must now read "no demonstrated saving that also meets the field criterion at core permittivity 400". At permittivity 100 the saving is real and small.

## Limits

- One frequency, one outer radius, one core offset, two contrasts. One fit seed on three of the five meshes for A.
- No timing claim. Cells shared the host with other runs.
- The cause of the dense-list fallback and of the A rejections was not traced.
- The −80 dB region is untested; these bodies have no deep nulls (deepest sample about −23 dB).
- Windows not executed.

## Suggested next evidence

1. Trace which interaction lists fall back at 2,208 and 2,400 sides and why (tree split, admissibility or fit tolerance), for A and C together.
2. Find what limits the HH field accuracy of the fully compressed flux fit at contrast 400. A fit that needs dense fallback to reach 1e-10 has no storage advantage.
3. Any future claim for this method should be stated over at least three neighbouring meshes and three seeds, since single cells are unrepresentative in both directions.

## Scorecard

Identity, workload, accuracy and physics: covered above. Cost: request counts, ranks and retained bytes only; wall time N/A. Limits applied unchanged: 1e-12 physical and equilibrated, 1e-10 channel-peak field, condition limit 1e6.
