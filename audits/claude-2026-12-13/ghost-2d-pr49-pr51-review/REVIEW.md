# GHOST 2-D — independent review of PR #49 (update) and PR #51

Date: 2026-12-13. Two separate passes, plus an investigation of the
compressed inverse rank rejection.

| Pass | Reviewed | Against | Verdict |
|---|---|---|---|
| 1 | PR #49 `774366d4e87d840d79aa0218950291c7905dfd5d` | `d774abc5` | **APPROVE WITH ONE CONDITION** — may leave draft; fix finding G1 before merge |
| 2 | PR #51 `f2b7b7c68ddd3f031b6ec8978858ea6f79c666ad` | `774366d4` | **APPROVE** — no CI has run on this head yet |
| 3 | Rank rejection, bridge 1 GHz N=192 | — | Pre-existing clustering defect on main; not caused by #49 or #51 |

Main: `9908a56c9024c391468e0d10e236d30eead8c2e2` (#48 and #50 merged).
Host: Linux x86-64, 4 cores, ~15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Windows: not run by me. The `windows` CI check is green on `774366d4`;
**no check run exists for `f2b7b7c6`** (PR #51 targets the #49 branch).
No product branch was modified or merged. All experiments that change
behaviour (tie-aware ordering) were in-memory patches inside my own scripts.

References are my own: graded Q2 FEM with PML (`scripts/fem.py`) and, for the
exponent, my own angular eigen-solver (`scripts/t_wedge.py`).
Errors are relative to the channel peak, max over 5 monostatic angles.

---

## Pass 1 — PR #49 update

### 1.1 What was requested last time and what I found now

| Item | Result |
|---|---|
| Junction certification safeguard | **Works.** Certified TE and two-channel runs raise `JunctionLimitedError` before assembly for ν < 0.25; TM-only still certifies. Global and adaptive strategies, monostatic; production driver reports `FAILED` for that file and continues with the others. |
| Screening exponent | **Correct.** `_wedge_exponent` equals my independent eigen-solver in 36 cases (perpendicular, oblique 45°/20°, outer/inner corner; ε 2.2–100) to 4 digits. The flat-face formula is the minimum in all of them, so `min(flat, wedge)` is conservative. |
| Threshold ν < 0.25 (\|ε\| > 5.83) | **Adequate.** ε = 5.5 (ν 0.257, not flagged): certified TE true error 2.96e-4 vs estimate 5.92e-4 (honest). ε = 5.9 flagged. |
| Relative grading floor | **Works as described**, `max(s/2^18, 4 nm)` at flagged contacts only. Contact panel 1.2e-8 m at n=16; the 4 nm cap already binds from n=64 on these 5 cm bodies (5.25e-9 m). Conditioning stays acceptable (7.5e3 → 4.5e5 from n=16 to 256, residual ≤ 5e-15). |
| Optional Aitken study | **Works.** Reduces the TE error 4–25× (table below); withholds nothing wrongly in my cases; never certifies. |
| Updated FEM references | **Correct**; they are my values from the previous audit, tolerance tightened to 5e-4. |
| Frequency-dependent materials | **Works.** Screening is per frequency; a table sweep equals separate constant-material runs bit-for-bit. A sweep with one flagged frequency refuses the whole certified sweep (TM-only still certifies). |
| Narrow gaps | **Documentation only, and incomplete — see G1.** |
| Standalone TM accuracy | **Good.** Certified TM true error 1.4e-6 … 8.8e-4, always below the estimate (ratio ≤ 0.3), including ε = 40/100, lossy 4−20j and μ = 40. |
| Compatibility with main | Clean local merge; 71 tests pass; 24 existing cases bit-identical to main (dense and compressed); sheet-dielectric results identical before/after the merge. |

Certified runs, adaptive strategy (`raw/guard1.log`, `guard2.log`):

| Case (contact) | ν | Certified pair / TE | TM-only: true vs estimate |
|---|---|---|---|
| ε 3.4 | 0.316 | passes: TE true 1.8e-4, est 4.0e-4 | 4.1e-6 vs 5.5e-5 |
| ε 5.5 | 0.257 | passes: TE true 3.0e-4, est 5.9e-4 | 2.4e-6 vs 6.3e-5 |
| ε 5.9 | 0.249 | refused | certifies |
| ε 12 / 9 | 0.18 | refused | 1.1e-5 vs 1.5e-4 |
| ε 40 | 0.10 | refused | 8.8e-4 vs 1.35e-2 |
| ε 100 | 0.064 | refused | 1.7e-4 vs 2.8e-3 |
| ε 4−20j | 0.14 | refused | 1.4e-6 vs 1.8e-5 |
| μ 40 (ε 2) | 0.39 | passes (no TE reference) | 4.9e-5 vs 2.5e-4 |

Contact study `scripts/check_twod_sheet_contact.py` vs my FEM (`raw/study.log`),
P1 n=64:

| Case | coarse | middle | fine (= normal solve) | Aitken |
|---|---|---|---|---|
| ε 12 / 9 | 4.6e-4 | 2.2e-4 | 1.1e-4 | 3.0e-5 |
| ε 4−20j | 7.2e-3 | 4.6e-3 | 2.9e-3 | 1.1e-4 |
| ε 40 | 1.5e-2 | 9.5e-3 | 6.2e-3 | 3.7e-4 |
| ε 100 | 1.6e-2 | 1.2e-2 | 8.4e-3 | 1.1e-3 |

The specified-mesh TE error at ε = 40 is still 6e-3 and does not improve with
n (the 4 nm cap); that is acceptable because the result is flagged, the
report says so, and certification is refused.

### 1.2 Findings

**G1 (Medium, condition for merge) — a card end close to, but not touching, a
high-permittivity body certifies with an optimistic TE estimate.**

`screen_junctions` (`twod/formulations/sheet_dielectric.py:37–88`) only looks
at welded contacts (`if key not in outgoing or key not in incoming: continue`).
A free end 1–100 µm from the face is not screened and gets no local
refinement, yet the field there is nearly as singular as at a contact.

Certified adaptive runs, all **passed** (`raw/guard3.log`):

| Body ε | Gap | True TE error | Certified estimate | Under-report |
|---|---|---|---|---|
| 40 | 100 µm | 2.3e-2 | 1.2e-2 | 1.9× |
| 40 | 10 µm | 5.0e-2 | 1.4e-2 | 3.5× |
| 40 | 1 µm | 6.8e-2 (≈0.6 dB at peak) | 1.5e-2 | 4.6× |
| 12 | 10 µm | 2.0e-2 | 5.2e-3 | 3.8× |
| 3.4 (previous audit) | 1–10 µm | 9e-3 | 2.4e-2 | honest |

The reference is trustworthy: a hand-graded GHOST geometry (vertices placed
geometrically toward the gap, `scripts/t_gap.py`) converges to my FEM value
within 1.1e-4, while the plain geometry is 4.4e-2 / 2.7e-2 / 1.5e-2 off at
16 / 64 / 128 panels per edge (`raw/gap.log`). TM is unaffected.

The new documentation quotes "around 0.9 %" for 1–10 µm gaps; that number is
for ε = 3.4 only.

Required: extend the screen to a free sheet end whose distance to a TYPE 3
boundary is small (suggest: less than the larger incident panel, or λ/50)
when that body has ν < 0.25 — treat it as junction-limited (warn, refuse TE
certification). Optionally grade both facing edges toward the gap.
Minimum alternative: correct the documentation to state the dependence on
permittivity and that certification is not reliable there.

**G2 (Low) — relative floor is only relative until the 4 nm cap.** With 5 cm
bodies the cap binds from n = 64. Exact scale invariance holds at n = 16
(≤ 2e-13) and is lost at n = 64 (TE 5e-4 at ε 40, panel counts differ),
`raw/scale.log`. Ordinary (unflagged) contacts still use the absolute 1e-7 m
floor (3.5e-5 change under scaling). Harmless; document.

**G3 (Low) — one flagged frequency refuses the whole certified sweep.**
Reasonable, but the message does not say which frequency; the per-frequency
records exist only in specified-mesh metadata.

**G4 (Low) — production console does not print the junction warning** for
specified-mesh runs; it is in the result metadata and `solver_report_text`
only. Console prints no solver warnings at all (pre-existing behaviour).

**G5 (Low) — bistatic certified refusal and P2/P3 certified refusal** were
exercised only through Codex's own tests, not by my scripts.

### 1.3 Can #49 leave draft?

Yes. Every safeguard requested in the previous review is present and
verified against independent references. One merge condition remains: G1.

---

## Pass 2 — PR #51 (fused assembly, dense block reuse)

### 2.1 Code reading

* `_layers` (`sheet_dielectric.py:242–264`) calls the existing fused kernel
  `_assemble_linear_operator_matrices_multi` with `additional_operator_outputs`
  (already used by the dielectric path; `twod/operators.py` is untouched).
  Falls back to separate calls for unequal quadrature orders or when only
  one layer is requested.
* `_dense_matrix` (`:267–307`): after TE, the restored matrix is reused for
  TM; only the interior-derivative block is rescaled (1/ε → 1/μ per body) and
  sheet rows/columns are recomputed. I checked which entries are
  polarisation-dependent (sheet rows incl. TE pins, sheet columns, interior
  ratio) — the code refreshes exactly those.
* Restore relies on the existing `DenseFactor.restore_original`
  (`twod/fields.py:147–157`), with `session.pending` cleared on any failure.

### 2.2 Verification

**Equivalence to #49** (`raw/fuse.log`): 23 scenes — bridge P1/P2/P3,
bistatic, three frequencies, inches, free ends, corner contact, flagged
ε 12 and ε 40, magnetic lossy, two cards, 10 µm gap, tapered card, reactive
lossless, three bodies, two bodies sharing one material flag, CSV material
and impedance tables, curved blobs with bowed and tapered cards (P1, P2),
card ring around a cylinder.

| Comparison | Largest difference |
|---|---|
| #51 dense vs #49 dense | ≤ 4e-14 (inches case 1.3e-9, see note) |
| #51 compressed vs #49 compressed | ≤ 2.1e-15 (inches 2.6e-12) |
| #51 compressed vs #51 dense | ≤ 1.4e-11 |
| #51 disk-backed vs in-memory residual storage | exactly 0 in all 23 |
| Reuse counter | 1 per frequency in every dense pair run |

Note: the inches case is electrically tiny (25 MHz, condition 1.2e6); #49's
own compressed-vs-dense difference there is 2.5e-9, so this is conditioning,
not fusion.

**Reused TM matrix vs freshly assembled TM matrix** (2,769 unknowns,
`raw/reuse2.log`): max entry difference 6.6e-17 (matrix max 1.0). Pair HH vs
standalone TM 1.5e-13, equal to the LAPACK residual level.

**Reuse under other settings** (`raw/reuse.log`): mirror LU on, disk residual
+ mirror, 4 threads, automatic backend, angle batch 2 — all reuse once and
match #49 to ≤ 6e-15.

**Performance, 1 thread, two curved bodies + bowed card + tapered free card**
(`raw/prof5.log`):

| Unknowns | Backend | #49 time | #51 time | Speed-up | #49 peak | #51 peak |
|---|---|---|---|---|---|---|
| 5,489 | dense (memory) | 73.5 s | 30.7 s | 2.4× | 1,083 MiB | 1,072 MiB |
| 5,489 | dense (disk) | 69.6 s | 30.5 s | 2.3× | 625 MiB | 625 MiB |
| 5,489 | compressed | 54.4 s | 34.7 s | 1.6× | 329 MiB | 328 MiB |
| 10,923 | dense (memory) | 263.9 s | 144.8 s | 1.8× | 3,838 MiB | 3,829 MiB |
| 10,923 | dense (disk) | 258.5 s | 145.8 s | 1.8× | 2,024 MiB | 2,026 MiB |
| 10,923 | compressed | 129.6 s | 85.4 s | 1.5× | 647 MiB | 652 MiB |
| 21,790 | compressed | 368.7 s | 250.8 s | 1.5× | 1,497 MiB | 1,519 MiB |
| 5,489 (4 threads) | dense | 28.8 s | 13.8 s | 2.1× | 1,085 MiB | 1,097 MiB |
| 5,489 (4 threads) | compressed | 28.6 s | 20.4 s | 1.4× | 385 MiB | 405 MiB |

Dense assembly alone: 154.7 s → 44.1 s at 10,923 unknowns (3.5×); the LU
(83 s) now dominates. Peak RAM unchanged within 1.5 % (4 threads compressed
+5 %); reuse does not hold a second matrix. Forecasts remain above measured
peaks. Results #51 vs #49 at these sizes: ≤ 2.6e-13.

**Compatibility:** local merge with main is clean; 73 tests pass; 24
existing cases bit-identical to main; sheet-dielectric results identical
before/after merge.

### 2.3 Findings

**F1 (process) — no CI run exists for `f2b7b7c6`.** Windows is unverified
for this commit. Re-target to main after #49 merges (or trigger the workflow)
and require green before merge.

**F2 (Low) — `_layers` bypasses `NativeOracle.primitive`'s 16 MiB query
guard and query cache.** Callers bound their tiles (512×512 dense fill,
bounded compressed queries), so no failure was observed.

**F3 (Low) — `reusable_dense_bytes` keys on quadrature orders (8, 8)**
(`twod/assembly/session.py:84`) while `_dense_matrix` keys on the oracle's
orders. Same as the existing dielectric path; only the memory credit would be
missed if orders ever differ.

**F4 (info) — compressed solves do not share body blocks between
polarisations** (documented). Remaining compressed gain is from fusion only.

No correctness issue found.

---

## Pass 3 — compressed inverse rank rejection (bridge, 1 GHz, N=192, 4,375 unknowns)

Reproduced on both revisions: `HierarchicalCapacityRejected: Off-diagonal
rank exceeds 273 (sampled residual 0.00373)`.

### Cause

`spatial_order` (`linalg/hierarchical.py:81–89`) sorts a cluster by the
coordinate of largest extent with a stable sort and cuts it at half the
count. When more than half of a cluster lies on an axis-aligned face, all
those unknowns tie on the sort coordinate. The cut then falls inside the tie
group, and the stable sort leaves them in index order: exterior unknowns
first, interior duplicates last. The two halves therefore contain *the same
nodes* — one half the exterior copies, the other the interior copies.

Measured on the rejected node (1,094 unknowns, cut 547 | 547;
`raw/rank1.log`, `raw/rank_block_summary.npz`):

* 347 coordinates are present in both halves (face x = −0.045 of the left
  solid);
* the off-diagonal block has numerical rank 352–362 at 1e-6 … 1e-12
  (largest singular value 0.52) — it contains the local coupling between
  collocated exterior and interior unknowns, which is not low rank;
* every other block in the tree has rank ≤ 49.

The node exceeds `DENSE_FALLBACK_LIMIT` = 1024 (`compressed/hmatrix.py:63`),
so `hmatrix_build.build` (`compressed/hmatrix_build.py:36–58`) cannot turn it
into a dense leaf and the rejection propagates. Below that size the same tie
is silently absorbed as a dense leaf (N ≤ 160 solve).

### Evidence it is the ordering and nothing else (`raw/rank2.log`, `rank3.log`)

| Experiment (forced compression, tolerances untouched) | Outcome |
|---|---|
| Bridge N=192 as drawn, #49 and #51 | rejected (rank > 273) |
| Bridge N=96 / 128 / 160 | solves |
| Bridge N=224 | rejected (rank > 317) |
| Same bridge rotated 7.3° (no ties) | solves; vs dense VV 7e-12, HH 1.3e-11 |
| Tie-aware ordering patched in memory (ties broken by the other coordinate) | solves; vs dense VV 1.5e-11, HH 1.0e-11 (#49 and #51) |
| **Current main, the two solids only, no card**, N=192 | solves |
| **Current main, the two solids only, no card**, N=260 (5,248 unknowns) | **rejected (rank > 328)** |
| Main, same, tie-aware ordering in memory | solves; vs dense VV 3e-11, HH 6e-12 |
| ε = 40 bridge N=256 (#49) | rejected (rank > 363) |

So: pre-existing on main, independent of cards, triggered by axis-aligned
faces holding more than half of a cluster larger than 1,024 unknowns in a
two-density formulation. Curved or rotated geometry is unaffected (my blob
scenes compress to 21,790 unknowns). Condition number (5.8e4) and dense
residual (2e-15) are normal; this is not ill-conditioning.

### Recommendation (separate PR against main; does not block #49 or #51)

1. In `spatial_order`, break ties with the other coordinate
   (`np.lexsort((coordinates[ids, 1-axis], coordinates[ids, axis]))`).
   Collocated copies then stay adjacent and a cut separates at most one pair.
   Verified in memory on main, #49 and #51 with unchanged tolerances.
2. More robust: cluster unique geometric nodes and keep all unknowns of a
   node in one cluster.
3. Add a regression test: two axis-aligned rectangles, forced compression,
   N large enough for a tie cluster above 1,024 unknowns.

Not checked: whether automatic mode fails on an axis-aligned problem that is
too large for dense. If automatic selects compression there, this defect
would make the problem unsolvable until fixed.

---

## Not verified

* Windows/macOS execution; GUI; GPU; BoR.
* PR #51 on Windows CI (no run exists).
* Mixed-precision LU with reuse (my option name was rejected by the settings
  validator; not pursued).
* Oblique / corner contacts and gaps against a field reference (exponent
  only). Gap behaviour for 5.8 < ε < 12 and for lossy bodies.
* Bistatic certified refusal through my own scripts.
* Dense above 10,923 unknowns; anything above 21,790.
* Automatic backend at sizes where it would choose compression on
  axis-aligned bodies.

## Reproduce

    git worktree add --detach /tmp/p49 774366d4e87d840d79aa0218950291c7905dfd5d
    git worktree add --detach /tmp/p51 f2b7b7c68ddd3f031b6ec8978858ea6f79c666ad
    git worktree add --detach /tmp/main 9908a56c9024c391468e0d10e236d30eead8c2e2
    cd audits/claude-2026-12-13/ghost-2d-pr49-pr51-review/scripts
    P49=/tmp/p49/tools/GHOST; P51=/tmp/p51/tools/GHOST; M=/tmp/main/tools/GHOST
    python fem_mono5.py ref.pkl; python fem_mono6.py ref.pkl   # FEM references (~15 min)
    #   (merge with the previous audit's fem_mono2.pkl for cases A, E, Y, Y100, Zl)
    python t_guard.py $P49 ref.pkl                 # safeguards, gaps (G1)
    PYTHONPATH=$P49 python t_study.py $P49 ref.pkl # contact study vs FEM
    python t_wedge.py $P49                         # exponent cross-check
    python t_freq.py $P49 /tmp/mat                 # frequency-dependent materials
    python t_gap.py $P49 ref.pkl                   # hand-graded gap check
    python t_fuse.py $P49 $P51 $P49/ghost_backend/geometry/geometries/material_examples
    python t_reuse.py $P49 $P51; python t_reuse2.py $P51 scene_700.geo 8
    export EX=$P49/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo
    python t_rank2.py $P49 bridge 192              # rejected
    python t_rank2.py $P49 bridge 192 rot=7.3      # solves
    python t_rank2.py $P49 bridge 192 order=tie    # solves
    python t_rank2.py $M bodies 260                # rejected on main, no card
    python t_rank2.py $M bodies 260 order=tie      # solves
    python t_rank1.py $P49 192 block.npz           # dumps the rejected block

`prof5.sh`, `reg5.sh`, `tests.sh` expect the worktree layout used during the
review (`R/t/{main,p49,p51,m49,m51}`, where m49/m51 are local merges with
main) and geometries from `mkscene.py`.
