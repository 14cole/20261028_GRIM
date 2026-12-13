# Independent review of GHOST 2D PR #54 (automatic refinement) and PR #55 (shared TE/TM assembly)

Date: 2026-12-13. Reviewer branch: `claude/stoic-johnson-3i6k4f`. Nothing was merged, no product
branch was changed, no pull request was opened. Product code was only ever exercised from detached
worktrees; every behaviour-changing experiment is an in-memory patch inside my own harness.

| Item | Revision |
|---|---|
| main | `8b7f11c2` |
| PR #54 `ghost-2d/sheet-refinement` | `b8380280e564a6b393b47bbc4d1c273f781cc070` (base main, draft) |
| PR #55 `ghost-2d/sheet-assembly` | `b396049d9dbf02524f80cd823699e3731282057f` (base PR #54, draft) |

Host: Linux x86-64, 4 cores, about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
**No Windows or macOS machine was available.** Windows evidence below is log inspection only.

## 1. Verdicts

| Scope | Verdict |
|---|---|
| PR #54 against main | **Sound; approve with conditions.** The correction is mathematically right, fixed every mixed-sheet case I tried, costs nothing measurable and changes nothing else. Two coverage gaps should be recorded or closed (M1, M2). |
| PR #55 against PR #54 | **Keep as opt-in; not ready for automatic selection.** The shared coefficients are exact to rounding and the default is untouched, but pairing can push a healthy polarization onto a weaker back end (H1), and the disk mode does not hold the "same memory as separate" claim beyond Codex's own benchmark (H2). |
| Both against main | **Net improvement with the default (`separate`) path.** Mixed-sheet accuracy improves (12 of 25 cases over the 1e-12 limit on main, none after), standard-mode results for every other formulation are bit-identical, default runtime and memory are unchanged. |

No Critical findings.

## 2. Findings

### High

**H1 (PR #55) — pairing couples the fate of both polarizations and can make the result worse.**
`sheet40` at P3 (4,711 unknowns). In separate assembly the TE operator is hierarchical and gets
PR #54's correction; the TM hierarchical operator is rejected ("sampled hierarchical operator error
exceeds the release limit") and falls back to tiled compression. With `memory` or `disk` the joint
build is rejected as a whole and **both** polarizations fall back to tiled compression, where
PR #54's check does not exist:

| P3 `sheet40`, 48 columns, dense reference | TE back end | equilibrated all-row BE | field error |
|---|---|---|---|
| main | hierarchical | 4.05e-12 | 6.7e-9 |
| PR #54, PR #55 `separate` | hierarchical + correction | 2.85e-14 | 5.6e-11 |
| PR #55 `memory` / `disk` | tiled | **1.96e-12** | **2.2e-9** |

So the opt-in modes are above the acceptance limit where the default is far below it, with no
warning beyond the generic "switched to tiled compression" (issued twice). Assembly was also slower
(about 39 s against 29 s, measured while other audits were running). Raw: `raw/M_sheet40_*_p3.json`.
Requested: when the joint build is rejected, retry the TE target alone before leaving the
hierarchical path; add this P3 case as a regression test.

**H2 (PR #55) — disk mode does not keep peak memory at the separate level in general.**
Codex's own 8,595-unknown benchmark reproduces here (418 / 561 / 427 MiB for separate / memory /
disk). On my asymmetric scene the disk overhead grows:

| unknowns | separate MiB | memory MiB | disk MiB | disk over separate |
|---|---|---|---|---|
| 1,527 | 173 | 195 | 174 | 0 % |
| 4,519 | 302 | 385 | 306 | +1 % |
| 8,517 | 508 | 696 | 566 | +12 % |
| 10,923 | 678 | 958 | 857 | +26 % |
| 14,997 | 1,037 | 1,507 | 1,361 | +31 % |
| 21,790 | 1,565 | 2,263 | 1,757 | +12 % |
| 29,940 | 2,418 | 3,618 | 3,212 | +33 % |

An RSS timeline at 14,997 unknowns (`raw/A_sc3850_*.json`) shows the disk-mode peak inside the
joint assembly (1,367 MiB at 90 s; assembly ends at 100 s with 1,017 MiB resident, against 682 MiB
at the end of a separate TE assembly). Only 131 of 477 MiB of the TM operator had been streamed by
then: `store_near` writes near blocks up to 4 MiB, everything else (larger near blocks and all
low-rank factors) stays in RAM until `finish`. The separate run peaks later, in factorization and
solve (1,033 MiB), so whether disk mode "costs nothing" depends on which phase dominates.
The forecast (2,442 MiB here) stays above every measured peak, so this is a claim and
efficiency problem, not an admission-safety problem.
Requested: stream low-rank factors and large near blocks as they are produced (or cap the resident
TM share), and restate the claim.

### Medium

**M1 (PR #54) — the equilibrated check and correction exist only in the hierarchical factor.**
The tiled compressed back end, which is what GHOST switches to after an `HMatrixRejected`, solves
mixed sheet problems without the check (H1 shows 1.96e-12 / 2.2e-9 there). In PR #54 alone I did not
find a case where this bites (the rejected polarization, TM, happens to be accurate), but nothing
enforces that. Requested: apply the same check in the tiled factor or state the limit in the
numerical-methods note.

**M2 (PR #54) — the default mode keeps the weakness that the contact-mode fit addresses.**
Dielectric-only multi-body cases, equilibrated all-row backward error against dense LU:

| geometry (unknowns) | standard | contact, main | contact, PR #54 | weighted / both |
|---|---|---|---|---|
| bodies100mm (4,348) | **1.65e-12** | 1.65e-12 | 1.31e-13 | 2.07e-13 |
| bodies600 (4,348) | **1.54e-12** | 1.16e-12 | 9.68e-14 | 1.6e-13 |
| two unequal bodies (2,488) | **2.30e-12** | 2.30e-12 | 2.09e-13 | 3.82e-13 |
| far-apart bodies (4,400) | **1.08e-12** | 1.08e-12 | 1.12e-13 | 1.84e-13 |
| three bodies (3,148) | 6.99e-13 | 3.36e-13 | 2.50e-14 | 4.1e-14 to 7.7e-14 |
| four slabs (5,276) | 1.64e-13 | 2.05e-13 | 3.86e-14 | 2.7e-14 to 5.7e-14 |
| nested body (3,304) | 1.63e-13 | 1.63e-13 | 1.63e-13 (not tightened) | 4.0e-15 |

The standard default is unchanged by the PR (results identical to main, as required), so this is
pre-existing and not a regression. But it shows the issue is not specific to contact mode, and
"far-apart bodies" shows it is not specific to near contact either: it is the unweighted fit on
several transmitting interfaces. The equilibrated metric is not part of acceptance for
dielectric-only systems, so these pass silently. The 1e-13 fit is a blunt rule: it applies to
every multi-interface conductor-free layout in `contact` mode whether or not it needs it
(three bodies, slabs), costs assembly time (below) and still leaves `standard` uncovered.
The correction introduced for sheets would address the same residual at the price of one extra
apply only when needed; I recommend evaluating that as the general mechanism (a later change,
not a condition for this PR). The nested case was run but I did not verify which material the
solver places inside; treat it as a smoke test only.

**M3 (PR #55) — scratch failures after the TE solve abort the run instead of rebuilding TM.**
Injected faults in forced compressed mode at 1,527 unknowns: a flipped byte → `OSError: TM block
checksum mismatch`; a truncated file → `OSError: Truncated TM block`; a refused reload →
`MemoryError`; out-of-space during the spool write → `OSError [Errno 28]`. Detection is correct, the
file was closed and nothing was left in the scratch directory in every case, but the TE work is lost
although TM could simply be assembled separately. Faults before any paired query (scratch missing,
RAM-backed `/dev/shm`, insufficient space at admission) do fall back to separate assembly with a
`RuntimeWarning` and give fields identical to separate. I could not observe the Automatic-mode
behaviour after such a failure: Automatic chose dense LU at every size I could afford (up to 8,517).

**M4 (PR #55) — the speed-up is geometry dependent.** Codex's benchmark reproduces (57.7 s →
37.6 s memory, 38.1 s disk; −35 %). On my scene the saving is 22–30 % from 4,519 to 29,940 unknowns
(37 % at 1,527). Assembly drops 32–36 %; factorization and solve are untouched, so the gain is
capped by the assembly share. Coefficient evaluations do halve (paired/separate 0.49–0.53).

### Low

- **L1 (PR #54)** Whole-batch decision at a hard threshold. `c_mag`: one batch sat at 9.92e-13
  (retained-operator estimate 9.78e-13) and was left alone while the next (1.65e-12) was corrected.
  Results therefore depend slightly on batch boundaries; the estimate and the dense value can sit on
  opposite sides of 1e-12 by the operator accuracy (about 1e-13).
- **L2 (PR #54)** Exactly one correction step, then a hard rejection. With the correction disabled or
  its sign reversed, forced compressed mode stops with a clear `HMatrixRejected` and the advice to use
  Automatic or Dense. Automatic-mode recovery not observed (see M3).
- **L3 (PR #54)** After correction the retained-operator estimate can understate the dense all-row
  value by orders of magnitude (`c_two` 2.4e-17 against 2.6e-14). It is bounded by the operator
  accuracy, stayed below 3e-13 everywhere, and exact sample rows are also checked, so I found no
  concealment above the limit; the reported `sheet_checked_error` should not be read as the true error.
- **L4 (PR #55)** Memory mode peak RSS is +12 % to +50 % over separate (table in H2).
- **L5 (PR #55)** The scratch file equals the TM operator (22 MiB at 1.5k, 1.23 GiB at 30k) and the
  page cache grew by the same amount. That is reclaimable and not in RSS, but counts toward a
  container memory limit under pressure. Spool write/read took 2.5 s / 3.2 s at 30k (negligible).
- **L6 (both)** The memory forecast is the same in all three modes and 1.5–3× the measured peak
  (7,394 MiB forecast against 2,418–3,618 MiB at 30k). Conservative, but it means the forecast gives
  no guidance for choosing between the modes.
- **L7 (PR #54 contact fit cost)** bodies600: 21.9 → 27.3 s (+24 %; Codex +8 %), bodies100mm about
  19.7 → 22.6 s (+15 %; Codex +19 %), two runs each. Operator storage +3 to +7 %, peak RSS +2 %.

## 3. PR #54 in detail

**Derivation.** With row scales `D_r`, column scales `D_c` and `B = D_r^-1 A D_c^-1`, the metric is
`||D_r^-1 r||_1 / (||B||_1 ||D_c x||_1 + ||D_r^-1 b||_1)`: the Rigal–Gaches normwise backward error
of the equilibrated system in the 1-norm, the same expression dense LU already used (the PR moves it
into one shared function). It is the right measure when rows differ by orders of magnitude, which is
what the sheet trace equations do. It is a normwise measure: it does not bound each row separately.

**Correction.** `inverse()` returns `r = A x − b`; the code does `x -= M^-1 r`, recomputes `r` with
the retained operator and re-checks physical, scaled, exact-sample-row and equilibrated errors.
Sign and orientation are right: forcing the opposite sign, or skipping the update, is rejected.
On `sheet40` 71 of 72 TE columns were over the limit before and none after; in every corrected batch
of the 25-case battery no previously acceptable column got worse (it improved by 1.5× to 80×).
Non-corrected batches are returned unchanged.

**Does correcting against the compressed operator hide errors?** Before correction the
retained-operator estimate matched my dense-operator value to three digits in all 12 corrected cases
(for example 1.086e-11 against 1.087e-11). After correction see L3.

**Mixed-sheet battery (25 geometries, 144 columns, all rows against dense LU):**

| | main | PR #54 |
|---|---|---|
| cases over 1e-12 (equilibrated) | 12 | 0 |
| worst equilibrated backward error | 7.36e-11 | 9.92e-13 (uncorrected batch, L1) |
| worst field error against dense | 4.2e-8 | 5.0e-10 (condition 5e4) |
| cases needing correction | — | 12 |

Covered: permittivity 10–200 and 40−5j, lossy and magnetic neighbours, reversed card, two cards,
rotated card, narrow gap, attached and floating cards, tilted/bridge benchmarks, weighted/contact/both
modes, P2, P3 (hierarchical target) and bistatic. Table: `tables/pr54_mixed_sheet.txt`.

**Claims.**

| Claim | Result |
|---|---|
| ε=40: 1.98e-9 → 1.27e-11 | **Reproduced** (1.978e-9 → 1.27e-11). |
| ε=100: 5.61e-10 → 1.84e-12 | **"Before" not reproduced.** My main result is already 5.3e-11 with equilibrated error 2.5e-13; no correction triggers and PR #54 is identical. |
| ε=4−20j: 1.60e-10 → 4.40e-12 | **"Before" not reproduced.** Main 4.9e-12, no correction, identical. |
| eight cases, max 8.08e-13 / 3.49e-11, three corrected | Consistent in kind; my wider battery gives 9.92e-13 / 5.0e-10 with 12 of 25 corrected. |
| no runtime penalty | **Confirmed.** main / PR #54 medians 73.6 / 73.6 s (8.5k), 106.0 / 107.4 s (11k), 164.5 / 164.0 s (15k); peaks identical. |
| contact fit accuracy | **Reproduced** (1.16e-12 → 9.7e-14; 1.65e-12 → 1.31e-13). Cost see L7. |
| slab rank still 151 | Confirmed (151 in all four modes, both trees). |

**Unchanged behaviour.** Fields are bit-identical between main, PR #54 and PR #55 for PEC, IBC,
sheet + PEC, sheet only, coated conductor (standard; tight compared on main and PR #54 only) and magnetic dielectric, and for
dielectric-only cases in standard, weighted and both modes. The diff touches no junction
certification or quality-gate code; every run reported the gate as passed. Cache invalidation after
a rebuild is by code reading (`_assemble` clears the cached scales) plus Codex's unit test, which
passes here; I did not construct a live rebuild.

## 4. PR #55 in detail

**Validity.** The four layer blocks of the exterior and the two traces of each interior surface do
not depend on polarization; only the test selection and material ratios do, and those are applied
after the cache. I recomputed every paired query separately on 11 geometries (16–26 million entries
each, including 40 shuffled rectangular queries per case): largest relative difference 3e-16.

**Accuracy (25 paired geometries, 144 columns, dense reference).** Worst equilibrated error
9.89e-13 in memory and disk (the same uncorrected batch as L1), worst field error 3.7e-10; memory
against separate differs by at most 4.9e-10 (both within their dense error; different pivots).
**Disk and memory fields are byte-identical in all 25 cases**, and also with 4 threads, batch 16, a
two-frequency sweep and P2. Larger audits: 8,517 unknowns memory 8.6e-14 / 7.8e-12; 10,923
unknowns disk 7.9e-14 / 7.1e-12.

**Fallbacks.** Bistatic runs, sheet + PEC geometries and dense-selected runs do not pair and give
identical results. An invalid mode value is refused at option validation.

**Scaling (1 thread, compressed only, fresh processes, rotated order, nothing else running).**
Wall time excludes my own exact-row check. Medians of 3 runs up to 8.5k, 2 runs at 11k and 15k,
**single runs at 22k and 30k**.

| unknowns | main s | separate s | memory s | disk s | saving mem / disk | scratch MiB | rank far / inverse |
|---|---|---|---|---|---|---|---|
| 1,527 | 8.4 | 8.1 | 5.1 | 5.4 | 37 % / 33 % | 22 | 47 / 59 |
| 4,519 | 31.9 | 30.6 | 21.7 | 23.3 | 29 % / 24 % | 86 | 64 / 78 |
| 8,517 | 73.6 | 73.9 | 54.4 | 53.5 | 26 % / 28 % | 191 | 81 / 102 |
| 10,923 | 106.0 | 107.2 | 82.1 | 78.3 | 23 % / 27 % | 283 | 93 / 116 |
| 14,997 | 164.5 | 163.4 | 118.8 | 122.8 | 27 % / 25 % | 477 | 109 / 140 |
| 21,790 | 312.0 | 301.5 | 217.1 | 210.7 | 28 % / 30 % | 741 | 121 / 178 |
| 29,940 | 569.7 | 515.6 | 385.6 | 404.6 | 25 % / 22 % | 1,232 | 147 / 224 |

Operator and inverse storage are the same in all modes (2,481 and 1,442 MiB at 30k). Sampled
backward errors are 4e-14 to 4e-13 in every mode. My independent check on 64 random exact rows per
batch (row residual over row norm times solution maximum plus right-hand side, a stricter measure
than the product's) gives 3e-13 to 2.3e-12 for separate and 3e-13 to 1.7e-12 for paired across the
sizes: no degradation from pairing. Far fields differ from separate by at most 2.6e-11.
Full table with stage times: `tables/scaling_timing.txt`.

**Should either mode become automatic?** No. Stay opt-in until H1 is fixed and tested, the disk
mode streams enough to hold its memory claim (H2), and TM is rebuilt after a scratch failure (M3).
After that, `disk` is the natural automatic candidate when disk-backed scratch exists; `memory` only
when the forecast shows room for a second operator.

## 5. Windows

Inspected, not executed: runs 49138195101, 49138195122 and 49138254521 are complete and successful on
Windows Server 2022; the logs show 99 tests for PR #54 (plain and in each of weighted/contact/both)
and 108 for PR #55, and worst audit figures equal to Codex's table (`ci/windows_ci_inspection.txt`).
On Linux I ran the suites myself: main 90, PR #54 99, PR #55 108, all passing.
No Windows evidence exists for the paired modes beyond unit tests.

## 6. Weaknesses of this investigation

- Linux only; one machine; scratch on a local disk. No slow, network or nearly full real disk; out of
  space and corruption were injected in memory, not produced by the filesystem.
- Timing at 22k and 30k is one run per mode. Main and separate are the same code path and differ by
  3 % and 10 % there, which is the noise to assume.
- Dense references stop at 10,923 unknowns; above that the evidence is sampled rows and agreement
  with separate assembly.
- Automatic-mode recovery after a rejection or scratch failure was not observed (Automatic selects
  dense at the sizes I could run). Low-memory admission of the pair was not exercised: lowering
  `GHOST_MAX_SOLVE_GB` did not change behaviour in my forced-compressed harness.
- Cancellation was simulated by raising `KeyboardInterrupt` during the spool write (file closed,
  nothing left behind); no real user cancellation through the application.
- P3 was run on one geometry only; H1 may be more or less common than that suggests.
- Threads > 1 and frequency sweeps were checked for correctness at 1,527 unknowns only, not timed.
- I could not reproduce two of Codex's "before" figures and do not know the settings that produced
  them; the corresponding "after" values are consistent with mine.
- The nested-body geometry runs, but its material assignment was not verified.
- The exact-row measure in the scaling table is my own definition, not an acceptance criterion.

## 7. Required before merging

PR #54: none blocking. Record M1 and M2 as known limits (or close M1), and correct or explain the
two unreproduced "before" figures.

PR #55 (to remain opt-in): fix H1 and add the P3 regression; restate the disk-memory claim or
implement streaming of the remaining blocks (H2); document the abort-on-scratch-failure behaviour or
rebuild TM (M3).

## 8. Recommended afterwards

1. Evaluate the single correction step for dielectric-only systems in every mode in place of the
   formulation-based 1e-13 fit (M2).
2. Put the equilibrated check into the tiled factor (M1).
3. Report a mode-specific memory forecast (L6).
4. Add a Windows audit job for `memory` and `disk`.
5. Decide per batch from the exact-row sample as well as the retained operator near the limit (L1).

## 9. Reproduce

Detached worktrees of the three revisions as `WORK/main`, `WORK/p54`, `WORK/p55`; scripts in
`scripts/`; geometries in `geo/` (large scenes come from `mkscene.py`, run at `m*4/350` GHz).

```
python hx.py ROOT GEO FREQ_GHZ meters METHOD OUT.json key=value ...
  METHOD   audit (compressed, then every row against dense LU) | compressed | dense | auto
  pair=separate|memory|disk     exp=standard|contact|weighted|both     degree=1|2|3   step=DEG
  rows=K (random exact-row check)   rsstrace=1   paircheck=N   sheetfault=record|nan|nocorr|wrongsign
  spoolfault=corrupt|truncate|writefail|loadmem|nospace|interrupt   tmpdir=DIR

s1.sh  PR 54 mixed-sheet battery        s2.sh  PR 55 three-mode battery     s3.sh  contact fit, unaffected formulations
t8.sh  scaling series                   p8a-d.sh  RSS timeline, Codex benchmark, fault and mode probes
tab8.py / ttab8.py / ptab8.py  tables from the raw JSON
H1:  python hx.py WORK/p55/tools/GHOST geo/sheet40.geo 1 meters audit out.json degree=3 step=15 pair=memory
```

Raw results: `raw/` (JSON per run; scratch paths replaced by `WORK`/`SCRATCH`), Codex benchmark
output in `raw/codex_benchmark/`, tables in `tables/`.
