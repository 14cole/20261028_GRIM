# PO Solver cross review 8

**The connected solver is worth pursuing at 3 and 5 GHz. A dependable full-size 10 GHz reference for oblique looks remains open.**

[Submission 153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) · [First joint correction 1790bfb6](https://github.com/14cole/20261028_GRIM/tree/1790bfb6232d10ba067d3589481c34472f7ba47c) · [Separate layer study 0d8c8204](https://github.com/14cole/20261028_GRIM/tree/0d8c82042370d2dd04815b8040811fb09d57171b) · [Round 7](../PO_REVIEW_7) · [Offline verification](verify.py)

| Study | Finding | Repeat from the review checkout |
|---|---|---|
| [R1 · Joint corrections](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230219396) | All 111 thin-contact failures cleared. The second change recovered the full slanted corner but cost 11 net passes on four held-back round bodies. | `bash PO_REVIEW_8/R1/run.sh` |
| [R2 · 10 GHz full size](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230483549) | All 144 broadside samples passed the 0.5 dB range screen. None of the 288 oblique samples did. | `bash PO_REVIEW_8/R2/run.sh` |
| [R2 follow-up · Diagonals](R2/diagonals) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230590825) | Reversing only the fin diagonals moved 160 oblique levels over 3 dB. The same change on the planar wall moved 76. | `bash PO_REVIEW_8/R2/diagonals/run.sh` |
| [R3 · Current paths](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230408795) | The root constraint moved 308 of 508 screened oblique levels by over 3 dB, versus zero for removing only direct interaction between fin interiors. | `bash PO_REVIEW_8/R3/run.sh` |
| [R4 · Reduced solver](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230545760) | On a second full-size drawing at 5 GHz the reduced solver missed zero of 348 screened samples. PO missed 138 and the GHOST option missed 104. | `bash PO_REVIEW_8/R4/run.sh` |
| [R5 · Coatings](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230290961) | Finite layers agreed with a sphere series within 0.089 dB. On an assembly a material pair skipped a 0.3 mm layer. | `bash PO_REVIEW_8/R5/run.sh` |
| [R6 · Numerical defects](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230241963) | Two trial normalizations cleared 51 and 15 targeted misses but left the same 399 of 1,091 screened whole-body samples outside 3 dB. | `bash PO_REVIEW_8/R6/run.sh` |
| [R7 · Design rankings](R7) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230657868) | PO ranked 78.2% and the option 84.2% of 1,525 eligible held-back single-look pairs correctly. Another 1,715 failed the primary reference test. | `bash PO_REVIEW_8/R7/run.sh` |
| [R8 · Desktop resources](R8) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230492702) | The largest solve used 3.652 GB and 6.65 CPU minutes. The 32 and 64 GB planning estimates extrapolate from smaller grids. | `bash PO_REVIEW_8/R8/run.sh` |

## What to act on

1. Keep the joint contact correction. Retain C53, the disappearing rim and the thin coated disk as regressions. The metal-face grouping trial fixed a small list dependence. The shared-frame and shared-diagonal trials introduced other failures.
2. Test the 10 GHz wall spacing next. Even at high mesh numbers the strip between the end of each root and the circular seam retains a 12.7 mm interval. Refine it independently of the fin faces, with both diagonal choices. Until stable, use the broadside reference only for this drawing.
3. Keep current continuity and two-way wall interaction in the reduced solver. The full-size tests compare related calculations. The unequal-wing and four-fin whole-body checks are smaller. Further validation should include an independent full-size result.
4. For ranking, report how many pairs the controls can resolve. Performance varies strongly by sector, even when the predicted change looks substantial.

## Scope and reproduction

The branch `codex/po-review-8-153e3a44` starts at [the Round 7 review](https://github.com/14cole/20261028_GRIM/tree/c7b9421028c2cce1eea4cdf6767134b3dcf05fe4). All additions are confined to this directory. [The export helper](archive.sh) reads pinned application commits in scratch directories. Application files and submission branches are unchanged. Codex built the trial solvers, numerical controls and fixtures outside GRIM. The round-body operators are GHOST's. No physical measurements enter this round.

The tab option is **Solve the round body with GHOST**. It uses the complex field PO(whole) − PO(bare) + GHOST(bare). The external solver solves the wall and fins together with the round sections. Their results are reported separately.

Azimuth increases from +x toward +y and elevation increases from the waterline. Charts show levels and signed differences over azimuth. A miss means an absolute difference strictly above 3 dB before rounding. Each report identifies the control for depth and differences. Stability across discretizations cannot exclude shared error. Symmetry-related directions and overlapping averages are correlated.

Run `python -B PO_REVIEW_8/verify.py` to check the saved evidence without recomputing fields. The tested environment uses Linux, Bash, Python 3.12, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and Matplotlib 3.10.8. Full reruns also need Git history or access to the pinned commits, the project dependencies and g++ for the numerical kernels. Use a review checkout with its preceding reviews intact. The runners replace their own result files. The dense calculations use one worker per run. Wall times vary with shared load. Each command reproduces one report using the stated archived controls.
