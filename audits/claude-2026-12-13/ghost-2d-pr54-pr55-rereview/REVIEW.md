# Independent re-review of GHOST 2D PR #54 and PR #55 (updated revisions)

Date: 2026-12-14. Reviewer branch: `claude/stoic-johnson-3i6k4f`. Previous audit: `9c6df5d`
(`audits/claude-2026-12-13/ghost-2d-pr54-pr55-review/`). Nothing was merged, no product branch or
main was changed, no pull request was opened. Product code was run only from detached worktrees;
every fault or forced fallback is an in-memory patch inside my own harness.

| Item | Revision |
|---|---|
| main | `8b7f11c2` |
| PR #54 `ghost-2d/sheet-refinement` | `4c9048cc3a6a904198d8b7e3e92d3aa9242d2760` (previously `b8380280`) |
| PR #55 `ghost-2d/sheet-assembly` | `5b0ced4bbaa9ae5ddf381376062e58ca78476029` (previously `b396049d`; stacked on `4c9048cc`) |

Host: Linux x86-64, 4 cores, about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
**No Windows or macOS machine.** Windows evidence is log inspection only.

## 1. Verdicts

| Scope | Verdict | Blockers |
|---|---|---|
| PR #54 | **Approve.** M1 is fixed and verified, M2 is documented accurately, the baseline discrepancy is resolved. | None |
| PR #55 (as an opt-in feature) | **Approve.** H1, H2 and M3 are fixed and verified; default behaviour is unchanged. | None |
| Automatic selection of a pairing mode | **Not yet; assessed separately in section 5.** `disk` is now a credible candidate, `memory` is not. | Evidence gaps, not defects |

No Critical or High findings remain. No performance regression was found in either PR.

## 2. Status of the previous findings

| Previous finding | Status | Evidence |
|---|---|---|
| H1 pairing drags TE to tiled compression (P3 `sheet40`) | **Fixed** | TE stays hierarchical in `separate`, `memory` and `disk`; all three give identical results |
| H2 disk mode holds most of TM in RAM | **Fixed** | 15k: 1,361 → 1,041 MiB (separate 1,029). 30k: 3,212 → 2,656 MiB (separate 2,416) |
| M1 tiled back end unchecked | **Fixed** | Tiled TE at P3: 2.0e-12 before, corrected, 8.5e-16 against dense |
| M2 standard mode above 1e-12 on dielectric-only bodies | **Documented** (not changed, as stated) | Text matches my measurements |
| M3 scratch failure aborts the run | **Fixed** | Corruption, truncation, write failure and refused reload all recover |
| Two "before" figures not reproduced | **Resolved; my error of setup** | Reproduced at the 48/96 mesh |

## 3. PR #54

**M1, tiled fallback.** The check and correction now live in the common factor class.
I forced a hierarchical rejection in the harness to drive mixed-sheet systems through the tiled
back end:

| Case (forced tiled) | Equilibrated before (retained operator) | Corrected | All-row error against dense | Field error |
|---|---|---|---|---|
| `sheet40` P3, TE (4,711 unknowns) | 2.0e-12 | 24 of 24 columns | 8.5e-16 | 1.4e-12 |
| `sheet40` P1 | 2.7e-13 | none needed | 2.7e-13 | 9.9e-11 |
| ε=45 variant | 4.0e-13 | none needed | 4.0e-13 | 2.3e-10 |
| `c_mag` | 1.5e-13 | none needed | 1.5e-13 | 5.2e-10 |
| `c_base`, `c_two`, `c_nofloat` | ≤ 1.3e-15 | none needed | ≤ 2.9e-15 | ≤ 1.8e-12 |

The P3 row is the case that previously ended at 1.96e-12 / 2.2e-9 without any check. In the natural
(unforced) P3 run the tiled TM factor now records `sheet_checked_error` as well.
Only one case needed the tiled correction, so that path rests on a single example plus Codex's unit
test.

**Hierarchical path unchanged.** All 25 mixed-sheet audits from the first review were rerun: every
backward error, field error and corrected-column count is identical to revision `b8380280`
(12 of 25 corrected, worst equilibrated error 9.92e-13, worst field error 5.0e-10).
PEC, IBC, sheet + PEC, sheet-only, coated and magnetic fields are bit-identical to main; contact,
standard and weighted dielectric-only fields are bit-identical to the previous revision.
Timing at 14,997 unknowns: main 154.8 s, PR #54 153.7 s (two runs each); peak 1,022 / 1,032 MiB.
No performance regression.

**Baseline reconciliation.** Codex is right. My ε=100 and ε=4−20j variants used the 64/128
mesh of `sheet40.geo`. At 48 panels per body edge and 96 on the card:

| Case, 48/96 mesh | main field error | PR #54 field error | Codex |
|---|---|---|---|
| ε=100 (1,211 unknowns) | 5.6e-10 | 1.8e-12 | 5.61e-10 → 1.84e-12 |
| ε=4−20j (1,221 unknowns) | 1.6e-10 | 4.4e-12 | 1.60e-10 → 4.40e-12 |
| ε=40 (1,216 unknowns) | 3.6e-12 | 3.6e-12 (no correction needed) | — |

Both claims reproduce. Note the mesh dependence: ε=40 needs correction at 64/128 but not at 48/96,
and the other two the reverse.

**M2 documentation.** The new paragraph is accurate, including its point that a correction on
the same approximate operator cannot remove error that is in the operator. That answers my earlier
suggestion to reuse the sheet correction for dielectric-only systems: I withdraw it.

**Automatic profile after a failed correction.** With the shipped Automatic profile and a RAM
budget that selects compression (4,190 unknowns, 0.7–1.0 GiB), an injected failed correction ends
the run with `HMatrixRejected` and a clear statement that a dense retry does not fit. It fails
closed; it does not try the tiled back end. I have never seen the correction fail without injection
(Low, L1).

## 4. PR #55

**H1.** `sheet40` P3, 144 columns, all rows against dense LU:

| Mode | TE operator | TM operator | Worst equilibrated error | Field error VV / HH |
|---|---|---|---|---|
| separate | hierarchical, corrected | tiled | 2.9e-14 | 5.5e-11 / 1.0e-13 |
| memory | hierarchical, corrected | tiled | 2.9e-14 | 5.5e-11 / 1.0e-13 |
| disk | hierarchical, corrected | tiled | 2.9e-14 | 5.5e-11 / 1.0e-13 |

A warning says the joint assembly was rejected and both polarizations are retried independently.
The same case passes in both new Windows audit jobs.

**H2.** Low-rank rows and near blocks are now streamed during assembly (combined limit 16 MiB).
At 14,997 unknowns 462 of 477 MiB of the TM operator are on disk before assembly ends (previously
131); resident memory at the end of assembly is 730 MiB (previously 1,017; separate TE alone 682) and
the peak moves to the solve phase, as in separate assembly.

**Scaling at 44 and 88 GHz** (`mkscene.py`, 3,850 and 7,700 vertices; 1 thread, compressed only,
fresh processes, rotated order, machine otherwise idle; time excludes my own row check).

| Unknowns | Mode | Time s (2 runs, median) | Saving | Peak MiB | Over separate | Scratch MiB (streamed in assembly) |
|---|---|---|---|---|---|---|
| 14,997 | main | 154.8 | — | 1,022 | — | — |
| 14,997 | PR #54 | 153.7 | — | 1,032 | — | — |
| 14,997 | separate | 154.5 | — | 1,029 | — | — |
| 14,997 | memory | 111.1 | 28 % | 1,505 | +46 % | — |
| 14,997 | disk | 113.4 | 27 % | 1,041 | +1 % | 477 (462) |
| 29,940 | main | 501.4 | — | 2,425 | — | — |
| 29,940 | separate | 494.6 | — | 2,416 | — | — |
| 29,940 | memory | 362.6 | 27 % | 3,620 | +50 % | — |
| 29,940 | disk | 358.6 | 27 % | 2,656 | +10 % | 1,232 (910) |

Previous revision, disk mode: 1,361 MiB at 14,997 and 3,212 MiB at 29,940 unknowns.
Individual runs: disk 348.7 and 368.5 s at 30k, separate 493.7 and 495.5 s.

Peak memory agrees with Codex's 30k figures (2,406 / 2,674 / 3,610 MiB). My times are slower than
Codex's (a different machine) but the ratios agree. Disk mode at 30k is still about 10 % above
separate (240 MiB); it was 33 %. There 910 of 1,232 MiB are streamed during assembly; the block rows
above the 16 MiB limit account for the rest. Operator and inverse storage, ranks, sampled errors and far fields
are the same as in the first review; paired far fields differ from separate by at most 2.0e-11.

**M3 and fault handling** (disk mode; forced compressed at 1,527 unknowns and the Automatic profile
with a 0.7 GiB budget at 4,519 unknowns, where Automatic selects compression and pairing):

| Injected fault | Outcome | Fields against separate |
|---|---|---|
| Flipped byte in scratch | Warning; TM rebuilt separately | ≤ 1.1e-11 (TE from pair, TM separate) |
| Truncated scratch file | Warning; TM rebuilt separately | ≤ 1.1e-11 |
| Reload refused (memory) | Warning; TM rebuilt separately | ≤ 1.1e-11 |
| Write failure at first block, and after 10 blocks | Warning; TE rebuilt separately, TM separate | identical |
| No space at admission / missing directory / RAM-backed scratch | Warning; separate assembly | identical |
| Cancellation during the spool write | Interrupt propagates | — |

In every case the scratch file was closed and the scratch directory was empty afterwards.

**Memory admission** (Automatic profile, 4,519 unknowns):

| RAM budget | memory mode | disk mode | Peak RSS |
|---|---|---|---|
| 0.7, 0.6 GiB | paired | paired | 443–452 MiB memory, 393–407 MiB disk |
| 0.5, 0.45, 0.4 GiB | planner selects separate polarizations | same | 322–337 MiB |
| 0.35, 0.3 GiB | refused: "No compatible backend fits" | same | — |

Every run stayed under its budget. This closes the gap I reported last time.

**Regression.** 13 paired geometries × 144 columns against dense LU give the same figures as before
(worst equilibrated 9.89e-13, worst field 3.7e-10); disk and memory fields are byte-identical in all
13 and with 4 threads, batch 16 and a two-frequency sweep. Paired coefficients equal separately
computed ones to 2e-16 (three geometries rechecked). Dense audit at 8,517 unknowns in disk mode:
8.6e-14 / 7.8e-12, with 183 of 191 MiB streamed.

## 5. Automatic selection (separate assessment)

Keep both modes opt-in for now, as instructed. My assessment for a later decision:

- **`disk`** now has the right properties: results byte-identical to `memory`, memory within 1–10 % of
  separate, 27 % less time, recovery from every scratch fault I injected, planner admission that
  works. Before making it automatic I would want (a) timing and memory on Windows above 4,711
  unknowns, (b) a real slow or nearly full disk rather than injected faults, (c) more than one
  thread at scale, (d) the P3 rejection path measured for time, since a rejected joint build is paid
  for and then repeated.
- **`memory`** should not be automatic: +45 % to +50 % peak memory for the same speed as disk.

## 6. Other items in the handoff

**Nested geometry.** Codex is right and my earlier row was wrong. With a counter-clockwise TYPE 3
inner contour the fields are bit-identical whether material 2 is ε=9 or ε=25, and bit-identical to an
explicit air void: flag 2 is ignored, silently. With a clockwise TYPE 5 contour (`5 1 0 1 2`) the
fields respond to material 2; setting the core equal to the shell reproduces the homogeneous body to
6e-5 and setting it to air reproduces the void to 3e-6 (different meshes). The cheat sheet does say
that a counter-clockwise TYPE 3 contour is an air void, so this is my input error, but the preflight
accepts a non-zero second material on TYPE 3 without a warning (Low, L2).
The true nested case (3,304 unknowns) follows the same pattern as the other dielectric-only bodies:

| Nested dielectric (TYPE 5) | Equilibrated all-row error |
|---|---|
| standard (main and PR #54) | **1.1e-12** |
| contact, main | 1.1e-12 |
| contact, PR #54 (1e-13 fit applies) | 1.0e-13 |
| weighted, both | 1.2e-13 |

**Standard dielectric compression.** I did not repeat Codex's six-case study. My existing data agree
in direction: standard exceeds 1e-12 on bodies100mm, bodies600, unequal bodies, far-apart bodies and
now the true nested case, and weighted compression brings each to 1.2e-13 – 3.8e-13. On bodies100mm
and bodies600 the weighted runs used 1.5 % and 2.3 % *fewer* coefficient evaluations than standard,
so the cost is negligible either way. I cannot confirm the 450/864 column count or the +0.81 %
figure; my audits record per-batch maxima, not per-column counts.

## 7. Remaining findings (all Low)

- **L1 (#54)** A rejected correction under the Automatic profile stops the run when dense does not
  fit; the tiled back end is not tried. Only reachable by injection so far.
- **L2 (geometry input, not these PRs)** Non-zero second material on a TYPE 3 contour is ignored
  without a warning.
- **L3 (#55)** Disk mode at 30k remains 10 % above separate. Block rows above the 16 MiB limit stay
  resident until assembly ends.
- **L4 (#55)** A rejected joint build is retried from scratch for each polarization, so the
  rejection case costs more than separate assembly. Not timed in isolation.
- **L5 (both, unchanged)** Whole-batch threshold decision (one batch left at 9.92e-13); memory
  forecast identical across modes and 1.5–3× the measured peak.

## 8. Windows

Inspected, not executed: runs 49168979633, 49168979634, 49169034501 and 49169034554 are complete
and successful on `windows-2022`. Logs show 100 tests for PR #54 and 110 for PR #55, and the two new
sheet-assembly jobs pass `sheet192` (paired) and `sheet40` P3 (TE hierarchical after the joint
rejection) with worst equilibrated errors 1.4e-14 and 2.9e-14. Two of the three compression-audit job
logs were not downloaded. Details: `ci/windows_ci_inspection.txt`.
On Linux I ran the suites: main 90, PR #54 100, PR #55 110, all passing.

## 9. Limits of this re-review

- Linux only; one machine; local scratch disk; faults injected in memory.
- Two timing runs per mode at each size; main and separate (same code path) differ by up to a few
  percent, which is the noise to assume.
- The tiled correction was exercised by one case; forced-tiled runs use a rejection I injected.
- Automatic-profile probes used a RAM budget to make Automatic choose compression at 4–4.5k
  unknowns and kept my mesh; the unconstrained profile chooses dense at these sizes.
- Dense references stop at 8,517 unknowns in this round (10,923 in the first).
- The 13-case paired regression is a subset of the earlier 25.
- No real cancellation through the application; no multi-thread timing.

## 10. Reproduce

Detached worktrees of the three revisions as `WORK/main`, `WORK/p54`, `WORK/p55`; scripts in
`scripts/`, geometries in `geo/` plus those of the first review; scenes from `mkscene.py`.

```
python hx.py ROOT GEO FREQ_GHZ meters METHOD OUT.json key=value ...
  new keys: forcetiled=TE|TM|both   profile=1 [ram=GiB] [keepmesh=1]   (others as in the first review)

q1.sh 1|2|3   PR 54 battery and forced-tiled runs | PR 55 P3, faults, regression | unaffected formulations
q2.sh         Automatic-profile recovery, admission sweep, true nested dielectric
t9.sh         44 GHz / 3,850 vertices and 88 GHz / 7,700 vertices, all modes, plus RSS timeline
M1:  python hx.py WORK/p54/tools/GHOST geo/sheet40.geo 1 meters audit out.json forcetiled=TE degree=3 step=15
H1:  python hx.py WORK/p55/tools/GHOST geo/sheet40.geo 1 meters audit out.json degree=3 pair=disk
```

Raw results in `raw/`, tables in `tables/`.
