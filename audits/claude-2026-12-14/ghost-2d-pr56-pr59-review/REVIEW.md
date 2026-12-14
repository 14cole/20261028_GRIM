# Independent review of GHOST 2D PRs #56, #57, #58 and #59

Date: 2026-12-14. Reviewer branch: `claude/stoic-johnson-3i6k4f`.

| Item | Revision |
|---|---|
| main | `1905b22e` (tree identical to the `5b0ced4b` I reviewed) |
| #56 `ghost-2d/rotated-gap` | `7cce5879` |
| #57 `ghost-2d/windows-sheet-scale` | `21f55461` |
| #58 `ghost-2d/material-warning` | `692c881c` |
| #59 `ghost-2d/automatic-sheet-retry` | `a91645fb` |
| combined (my scratch merge of all four onto main, clean) | not published |

All work was done in detached worktrees. No product branch, PR or main was changed. Nothing was
merged. Behaviour-changing experiments are in-memory patches inside my own scripts.

Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
**No Windows or macOS machine.** Everything marked "Windows" below is log inspection only.

## 1. Verdicts

| PR | Verdict | Blockers |
|---|---|---|
| #56 rotated-geometry correction (opt-in weighted mode) | **Approve** | None. Two Medium findings to record (cost at scale, one nested case that gets worse) |
| #57 Windows large benchmark (script and workflow only) | **Approve** | None |
| #58 TYPE 3 warning | **Approve** | None |
| #59 automatic tiled recovery | **Approve with one condition** | Decide and document the retry order when a dense retry is also admitted (M3) |
| Automatic selection of weighted compression | **Not ready** | See section 8 |
| Automatic selection of disk pairing | **Not ready** | See section 8 |

No Critical or High findings. Unit tests on Linux, executed by me: main 110, #56 117, #57 110,
#58 114, #59 114, combined 125, all passing. The Windows CI logs show the same counts.

## 2. Findings

### Medium

- **M1 (#56) Cost grows with the number of bodies.** At 14.5k unknowns, single thread, two repeats:

  | Case | Tree | Time | Peak | Operator | Max rank | Coefficients |
  |---|---|---|---|---|---|---|
  | two bodies, 80 µm gap (14,448) | main | 96 s | 1,119 MiB | 691 MiB | 55 | 74.2 M |
  | | #56 | 103 s (+7 %) | 1,194 MiB (+7 %) | 767 MiB (+11 %) | 90 | 78.2 M (+5 %) |
  | three bodies (14,462) | main | 112 s | 1,398 MiB | 921 MiB | 73 | 98.5 M |
  | | #56 | 139 s (+24 %) | 1,594 MiB (+14 %) | 1,112 MiB (+21 %) | 222 | 119.7 M (+22 %) |

  On the 52 small audited cases the median increase is 2.5 % in coefficients and 3 % in storage,
  with a maximum of 22 % and 26 % (nested ε=100 core). The inverse storage is unchanged.
- **M2 (#56) One nested geometry gets worse.** A clockwise TYPE 5 core with ε=25−1j inside ε=3.4:

  | Frequency | main weighted (VV / HH) | #56 weighted (VV / HH) |
  |---|---|---|
  | 1.0 GHz | 2.1e-11 / 8.0e-12 | 9.4e-11 / 5.5e-11 |
  | 1.7 GHz | 1.6e-11 / 6.7e-12 | **1.3e-10** / 3.9e-11 |
  | 0.6 GHz | 4.9e-11 / 1.1e-11 | 6.2e-12 / 2.4e-12 |

  The 1.7 GHz value is above the 1e-10 field limit that the benchmark scripts assert. All-row
  backward errors still pass (physical 5.3e-14, equilibrated 7.2e-14). Cores of ε=40, 60 and 100
  improve strongly (7.0e-10 → 5.9e-12, 1.2e-9 → 3.9e-11, 1.4e-10 → 4.3e-11).
- **M3 (#59) The tiled retry now runs before an admitted dense retry.** With no RAM cap at 10,923
  unknowns the Automatic plan is `compressed`, retry `dense`. After an injected rejected
  correction:

  | Tree | Recovery | Total time | Peak |
  |---|---|---|---|
  | main | dense | 170 s | 4,294 MiB |
  | #59 | tiles, one worker | 331 s | 1,665 MiB |

  (Machine was shared with other untimed jobs; treat the ratio as approximate.) My L1 finding was
  about the case where dense does not fit. Where dense does fit, this is a behaviour change that
  halves memory and doubles time. Either order is defensible. It is not described in the PR or
  in the new documentation paragraph.
- **M4 (#57) The disk-pairing memory premium is real, grows with thread count and varies between
  runs.** See section 4.

### Low

- **L1 (#56)** `both` mode does not receive the change: `rotated80` VV stays 7.7e-11 (weighted on
  #56: 4.6e-12, contact: 6.3e-12). This is as stated, but `both` is now the least accurate of the
  three on this case.
- **L2 (#56)** At a rotation of 0.1 rad the all-row physical backward error rises from 1.5e-13 to
  9.4e-13, close to the 1e-12 limit. Neighbouring rotations are at or below 1.5e-13.
- **L3 (#56)** The experimental section of `NUMERICAL_METHODS.md` is not updated for co-located
  sampling and the tighter fit.
- **L4 (#56)** Nested ε=100 core: all-row equilibrated error 2.0e-12 (main 2.6e-12). This is not an
  acceptance criterion for dielectric-only systems. Physical error is 2.6e-15.
- **L5 (#57)** One run per configuration. The two fault runs ran on a different runner from the
  separate/disk pair. One corruption position (last byte) and one early write failure.
- **L6 (#58)** The production console prints the warning once per frequency unit, so a sweep
  repeats it. The editor message no longer starts with `Row N 'name':` (it is still attached to
  the row). An undefined NEG_MAT flag on TYPE 3 is an editor error but only a solver warning
  (unchanged solver behaviour).
- **L7 (#59)** With 0.35 to 0.5 GiB the tiled retry is admitted and then stops on the retained
  storage cap part-way through assembly. It fails closed and stays within budget (peak 280 to
  359 MiB). The final error text is about storage, with the numerical cause only in the warning.
- **L8 (#59)** The stage profile of a recovered run covers the successful attempt only. The failed
  attempt appears as `backend_selection.failed_attempts[].wall_seconds`.
- **L9 (#59)** A failure at the second frequency replays both frequencies with tiles (153 s against
  81 s without the fault). This is documented as a possible cost.

### Not a defect

- The 1.83e-10 `c_base` VV difference (section 6).

## 3. PR #56

**What changes.** Only when `GHOST_HMATRIX_EXPERIMENT=weighted` and the system has more than one
transmitting interface: the first cross sample keeps co-located trace and flux columns together,
the cross fit tolerance is halved and the final truncation allowance drops from 0.5 to 0.05 of the
list tolerance (also on the exact-list shortcut).

**Headline case.** `rotated80`, 1.46 GHz, 2,896 unknowns, 144 columns, same-mesh dense LU:

| Tree | VV | HH | Equilibrated | Physical |
|---|---|---|---|---|
| main weighted | 7.7e-11 | 5.7e-12 | 1.0e-13 | 1.3e-13 |
| #56 weighted | 4.6e-12 | 1.4e-12 | 2.1e-14 | 2.2e-14 |

Codex's 4.61e-12 is reproduced. The 1.074e-10 baseline is not a main figure (main gives 7.7e-11),
consistent with Codex's note that it came from an intermediate prototype.

**My sweep.** 59 geometries, 8,496 columns, all against same-mesh dense LU, all rows. 52 use the
new sampling. 7 have one transmitting interface or sheets and give identical figures on both trees.

| Metric over the 52 | main weighted | #56 weighted |
|---|---|---|
| Worst field error | 1.2e-9 | 1.3e-10 |
| Median field error | 3.2e-11 | 1.0e-11 |
| Cases above 1e-10 field | 6 | 1 (M2) |
| Worst physical backward error | 1.4e-12 (rotation 0.12 rad) | 9.4e-13 (rotation 0.1 rad) |
| Worst equilibrated error | 2.6e-12 | 2.0e-12 (same case, L4) |
| Field error improved / worse | | 46 / 6 |
| Equilibrated improved / worse | | 52 / 0 |

Variations covered: 15 rotations from 0 to 2.9 rad, gaps from 5 µm to 20 mm, P1/P2/P3, ε up to
100, lossless, strongly lossy (4−20j), magnetic, identical materials, three bodies, a core inside
one of two bodies, nested cores of ε=9 to 100, 0.3 to 6 GHz, plus `bodies600`, `bodies100mm`,
`d_three`, `d_unequal`. Codex's `slabs4` case, run through Codex's script, improves from 5.7e-11 to
1.9e-11. Full table: `tables/pr56_audits.txt`.

**Unchanged modes.** Standard, contact and both give bit-identical fields on main and #56
(`rotated80`, rotation 0.1, nested ε=25, `d_three`). Weighted with a single interface, a coated
conductor and sheet cases are bit-identical too.

**Sampling function.** 4,000 random cases (1 to 4 co-located columns per site, tree order
shuffled or not): the sample always has exactly the requested count, sorted and unique. In a live
`rotated80` assembly 11,937 of 11,955 sites are pairs and 17 of 1,043 sampled sites are split.
Scratch use is 85 bytes per column against 256 reserved. Time is 0.02 s per assembly.

**Windows.** `rotated80` is audited inside a unit test, so it ran in the 117 Windows tests. The
Windows audit jobs cover eight other cases. Their figures agree with mine within noise except
`slabs4` weighted (Windows 7.4e-11, my Linux 1.9e-11, main on Linux 5.7e-11): field errors at this
level are platform sensitive.

## 4. PR #57

**Windows run 49187535778 (inspected).** Three jobs, all successful, `windows-2022`, Python
3.13.17. The printed records give exactly the reported figures: separate 323.26 s / 2,392 MiB,
disk 257.32 s / 2,896 MiB, write failure 315.00 s / 2,396 MiB, corruption 384.81 s / 2,926 MiB,
scratch 1,305,249,776 bytes, shared targets [1,1], [2,2], [1,1], [2,1], field differences against
separate 2.27e-11 (VV) and 1.30e-11 (HH). Job durations match the sum of the solves.
**I could not download the two raw artifacts**: the artifact storage host is blocked by this
session's network policy. The field arrays themselves are therefore unverified; the comparison
line in the log is what I checked.

**Method.** Time is the wall time of the solve call only (assembly, factorization, condition
estimate, solves). Peak is the Windows peak working set, or `ru_maxrss` on Linux. Each solve is a
fresh process. Acceptance uses the sampled backward error and a 1e-10 field limit against
separate assembly. No dense reference at this size.

**Linux, same script, executed by me** (30,212 unknowns, 88 GHz, 4 threads):

| Configuration | Time | Peak | Field difference vs separate |
|---|---|---|---|
| Separate | 279.0 s, 265.8 s | 2,932, 2,820 MiB | |
| Disk pairing | 227.1 s, 226.3 s | 3,524, 3,275 MiB | VV 2.29e-11, HH 1.30e-11 |
| Injected write failure | 280.4 s | 2,895 MiB | 0 (bit-identical) |
| Corrupted scratch byte | 321.7 s | 3,194 MiB | VV 2.29e-11, HH 0 |
| Memory pairing (my harness) | 216.3 s | 4,182 MiB | |

Disk pairing: 17 % faster, 12 to 25 % more memory (medians 226.7 s against 272.4 s, 3,400 MiB
against 2,876 MiB). Scratch 1,245 MiB. Both faults recover with the expected warning, shared
target counts match, scratch file closed and directory empty. This agrees with the Windows run
(20.4 % faster, 21.1 % more memory, 2.27e-11).

**Where the extra memory comes from.** RSS timeline at 4 threads:

| Mode | Assembly peak | TE solve phase | TM solve phase | Process peak |
|---|---|---|---|---|
| Separate | 1,770 MiB | 2,524 MiB | 2,650 MiB | 2,768 MiB |
| Disk | **3,447 MiB** | 2,856 MiB | 2,673 MiB | 3,447 MiB |

The disk peak is a transient of about 2 s near the end of joint assembly. It coincides with the
single coarsest interaction list (7,553 rows against 15,106 columns) being fitted for both
polarizations at once, while the finished TE operator (about 1.25 GiB) and the TM blocks above
the 16 MiB streaming limit (about 325 MiB) are still resident. Outside that transient disk mode
is within 1 to 3 % of separate. At one thread the premium was 10 % in my previous review; at four
threads it is 12 to 25 %. The planner forecast is 7,469 MiB for both modes, so admission is not
at risk, but the forecast says nothing about the premium.

**Is the premium justified?** As an opt-in, yes: about 50 s saved for about 0.5 GiB at 30k. For
automatic use, not yet (section 8).

## 5. PR #58

Executed on main and on the PR with 20 small geometries, three frequencies, both polarizations.

| Check | Result |
|---|---|
| TYPE 3 with NEG_MAT 2, 3, same as POS, or undefined | one warning in validation, metadata and quality report |
| Fields with and without the flag | bit-identical (also bit-identical to main) |
| Three-frequency sweep, direct solver | one warning in metadata, one line in the report |
| Production launcher (`local_twod_driver`) | `[warn]` line per frequency unit; text stored in the result's solver metadata |
| Boundary split into 4 or 6 segments | one solver warning naming up to four segments "and N more"; editor shows one per row |
| Mixed split (two flagged, two not) | names only the flagged segments |
| Two bodies, both flagged | one warning naming both |
| Counter-clockwise TYPE 3 inner contour (air void) with NEG_MAT 2 or 3 | warning; fields identical to NEG_MAT 0 |
| Clockwise TYPE 5 core, material 2 or 3 | no warning; fields change with the material (0.94 relative) |
| Clockwise TYPE 3 inner contour | orientation error, as on main |
| NEG_MAT −1 | rejected, as on main |
| TYPE 2 and TYPE 4 with NEG_MAT | old messages unchanged |
| TYPE 3 without the flag, TYPE 5 | no warning (no false positive) |
| BoR mode | validation and editor findings identical to main for all 20 cases |
| Tracked geometry scan | 34 files, 42 TYPE 3 lines, none with non-zero NEG_MAT (matches Codex) |

The warning text is accurate: the fields prove that the second material has no effect and that
the NEG_MAT side is air. The cheat-sheet example `5 0 0 1 2` for a clockwise core is consistent
with the solver. Not checked: whether the BoR solver honours NEG_MAT on TYPE 3 (the PR leaves BoR
untouched), and the GUI itself (only the audit class it calls).

## 6. PR #59

`c_base`, 1 GHz, global P1, Automatic profile, 30° step, 0.7 GiB, 4,190 unknowns.

| Case | main | #59 |
|---|---|---|
| No fault | hierarchical, VV 1.83e-10 vs dense | bit-identical to main |
| Correction zeroed, wrong sign, or rejection raised | fails ("Dense override … does not fit") | recovers with tiles: VV 1.77e-12, HH 5.9e-13, backward error 2.8e-15 against dense |
| Non-finite residual | fails | fails, no retry |

Codex's figures are reproduced (1.76e-12, 2.83e-15, peak 386 MiB; mine 392 to 403 MiB). My
recovery times are 50 to 250 s because the machine was shared; I did not time this in isolation.

| Further case on #59 | Result |
|---|---|
| Failure in TE only, TM only | both recover; identical fields |
| Failure after accepted batches (batch 4, 2nd call and 5th call) | recovers; fields identical between the two and to a clean tiled run within 9e-15 |
| Memory or disk pairing active | recovers with separate tiles; scratch directory empty |
| Second failure in the tiled factor | fails once with the tiled rejection; no loop |
| Injected `KeyboardInterrupt` | propagates, no retry |
| Injected `MemoryError` in the check | propagates, no retry |
| Explicit compression | no retry (`SheetCorrectionRejected`) |
| Explicit 2 assembly threads | retry keeps 2 threads; fields bit-identical to a clean tiled run |
| Automatic threads | retry uses 1 worker; fields within 4.4e-15 of a clean tiled run |
| Two frequencies, failure at the second | both replayed with tiles; within 4.6e-15 of a clean tiled run |
| Adaptive mesh strategy | recovers; within 4.4e-15 of a clean tiled run |
| 0.5, 0.45, 0.4, 0.35 GiB | retry starts, then stops on the storage cap (L7) |
| No RAM cap, 4,190 unknowns | Automatic selects dense; the path is never entered |
| No RAM cap, 10,923 unknowns | tiled retry runs ahead of dense (M3) |
| Memory before retry | RSS 282 MiB at failure, 174 MiB when the retry starts; peak 400 MiB against 399 MiB for a clean tiled run |
| Failed attempt cost | recorded (11 to 46 s) in `failed_attempts` |

No stale state found: every recovered result matches a clean forced-tiled run to rounding.
Not exercised: the production batch driver with a real failure (only the direct solver call),
certified mesh comparison, and a natural (not injected) rejection, which I have never observed.

**The 1.83e-10 `c_base` difference.** It is conditioning, not a defect. Evidence (hierarchical,
same mesh, dense LU reference, condition estimate 1.0e5):

| Variant | TE error before correction | VV field | HH field |
|---|---|---|---|
| Product (fit tolerance 1e-12, one correction) | 5.4e-12 | 1.83e-10 | 1.8e-11 |
| Fit tolerance 1e-13 | 5.4e-12 | 6.2e-11 | 1.2e-12 |
| Fit tolerance 1e-14 | 5.4e-12 | 5.7e-11 | 9.4e-14 |
| 1e-12 with two further corrections | → 2e-17 on the retained operator | 1.4e-10 | 1.8e-11 |
| 1e-14 with two further corrections | → 2e-17 | 1.9e-13 | 5.6e-14 |
| Tiled | 1.3e-15 | 1.8e-12 | 5.9e-13 |
| Weighted fit | 5.4e-12 | 5.7e-11 | 1.2e-11 |

Two parts add up. The hierarchical fit differs from the exact operator by about 1e-12 relative,
and the solution after one correction still has an equilibrated error of 5e-14. Both are
multiplied by the condition number of 1e5. Removing only one of them leaves 6e-11 or 1.4e-10;
removing both gives 2e-13. A backward error limit of 1e-12 permits a forward error up to about
1e-7 here, so 1.8e-10 is well inside the design. Corrective work is not warranted for accuracy:
the difference is about −195 dB relative to the peak field. If agreement with dense at 1e-11 is
wanted as a diagnostic, the lever is the fit tolerance, not the solve.

## 7. Combined branch

A clean merge of all four onto main (one auto-merged file). 125 unit tests pass.

| Check on the combined tree | Result |
|---|---|
| `rotated80` weighted audit | bit-identical to #56 alone (VV 4.6e-12) |
| Nested ε=25 weighted audit | bit-identical to #56 alone |
| `rotated80` standard | bit-identical to main |
| `c_base` Automatic, no fault | bit-identical to main |
| `c_base` Automatic, injected rejection | bit-identical to #59 alone; one failed attempt recorded |
| Same with weighted mode and disk pairing both enabled | recovers; bit-identical to #59 alone; scratch directory empty |
| All 20 TYPE 3 probes | identical to #58 alone |
| #57 script, small scene (3,041 unknowns), four modes | all pass; fields bit-identical to #57 alone; disk vs separate 2.7e-12 |

No interaction found.

## 8. Automatic selection

**Weighted compression: not ready.**
- For: on 52 multi-interface cases it meets the 1e-12 physical criterion everywhere, lowers the
  worst field error from 1.2e-9 to 1.3e-10 and never worsens the equilibrated error.
- Against: cost rises with body count (M1: +24 % time, +14 % memory for three bodies at 14.5k);
  one nested case regresses (M2); the largest dense-audited case is 5.8k unknowns; `both` and
  `contact` follow different rules, and contact is more accurate than weighted on several cases
  (`rotated80` 6.3e-12, rotation 0.1: 1.5e-12); no Windows audit of nested or rotated cases
  beyond the one unit test.
- Standard still misses 1e-12 equilibrated on some of these (rotation 0.1: 1.0e-12, nested ε=25:
  3.9e-12) while meeting the physical criterion, so there is no acceptance failure that forces a
  change of default.

**Disk pairing: not ready.**
- For: 17 to 20 % faster on two platforms at 30k, identical fields to 2.3e-11, every injected
  fault recovers, memory admission falls back to separate.
- Against: the peak premium depends on thread count and timing (10 % at one thread, 12 to 25 % at
  four), it comes from a transient that the forecast does not model, and the only evidence above
  30k unknowns is absent. An automatic rule would need a premium term in the forecast and a
  bound on the assembly transient.

## 9. Recommendations for further computational work

1. **Disk mode peak.** The premium is one transient. Candidates, in order of expected effect:
   spool the finished finer-level TE blocks as well while the two coarsest levels are fitted and
   reload them before the TE factorization (measured cost of reloading 1.2 GiB: 2.5 s); stream TM
   blocks above 16 MiB with a chunked reader (about 325 MiB at 30k); fit the single coarsest list
   with one worker. Any of these should bring disk mode to within a few percent of separate.
   These are proposals from RSS timelines, not tested changes.
2. **Weighted mode cost.** The truncation allowance of 0.05 applies to every list. The rank
   growth (73 → 222 for three bodies) suggests applying it only to lists that span two
   interfaces, or choosing it from the measured scale imbalance of the list.
3. **Tiled retry.** Use the configured worker count when live memory allows; one worker made the
   retry 2 to 3 times slower than a clean tiled solve on this host.
4. **Forecast.** 7.5 GiB forecast against 2.8 to 3.5 GiB measured at 30k. A tighter forecast
   would matter more for admission than either pairing mode.

## 10. Recommended merge order and conditions

1. **#58** first: independent, no numerical effect.
2. **#57**: scripts and a workflow only.
3. **#59**: after deciding M3 (keep tiles-first and document it, or try an admitted dense retry
   first). No code change is required if the current order is intended.
4. **#56**: last, opt-in only, with M1 and M2 recorded in the experimental notes.

The four merge cleanly in any order (one auto-merged file, `hmatrix.py`). Pairing and weighted
compression stay opt-in.

## 11. Regressions against main

- Default paths (standard compression, separate assembly, dense): none found. Bit-identical
  fields on every unaffected case I compared.
- #56, weighted mode only: M1 (cost) and M2 (one nested case).
- #59: M3 changes which recovery runs when dense is admitted.

## 12. What I did not do, and weaknesses

- No Windows or macOS execution. Windows evidence is 13 check runs read through the API and job
  logs. The two #57 artifacts could not be downloaded.
- Timings: two repeats at most, shared 4-core host. #59 recovery times were taken while other
  jobs ran and are not benchmarks.
- #56: no dense audit above 5.8k unknowns; the 14.5k runs use my 64-row exact metric (4e-14 to
  3e-13, better on #56). I did not find why the ε=25 core regresses.
- #57: nothing above 30,212 unknowns. The spike attribution is by timing coincidence in a
  4-thread run, not by allocation tracing.
- #58: GUI not driven; BoR solver not run.
- #59: all failures are injected. Production batch driver not exercised with a failure.
- The disk-mode and weighted-mode proposals in section 9 are untested.

## 13. Reproduce

```
cd audits/claude-2026-12-14/ghost-2d-pr56-pr59-review
# scripts expect R=<scratch> with worktrees R/t/{main,p56,p57,p58,p59,all}, geometries in R/geo, results in R/out
scripts/q56.sh main; scripts/q56.sh p56; scripts/q56b.sh ...; scripts/q56c.sh ...   # 59 weighted audits
python scripts/tab56.py R/out; python scripts/sum56.py R/out
scripts/q56d.sh                      # unchanged modes
python scripts/ds56.py R/t/p56/tools/GHOST geo/rotated80.geo 1.46     # sampling function
scripts/t56.sh                       # timing at 14.5k
scripts/t57b.sh                      # PR 57 script, six runs, then compare
python scripts/t58.py R/t/p58/tools/GHOST out.json                    # warning probes
scripts/q59.sh; scripts/q59b.sh; python scripts/tab59.py R/out        # recovery probes
scripts/qcb.sh; scripts/qcb2.sh      # c_base tolerance and extra-correction diagnostics
# M2: python scripts/hx.py R/t/p56/tools/GHOST geo/n5_cw_m25.geo 1.7 meters audit out.json exp=weighted
# M3: python scripts/hx.py R/t/p59/tools/GHOST sc2800.geo 32 meters auto out.json profile=1 keepmesh=1 step=30 sheetfault=reject
#     (sc2800.geo: python scripts/mkscene.py 2800 sc2800.geo)
```

Raw results are in `raw/`, tables in `tables/`, CI notes in `ci/`.
