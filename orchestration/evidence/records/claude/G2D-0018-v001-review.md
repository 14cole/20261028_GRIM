# G2D-0018 · independent review

**Reviewer:** claude · **Date:** 20 December 2026 · **Candidate reviewed:** evidence tree `b454c56e4e8c97d6fc1fdc668386565cee56b4f6` · **Product baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a research record.** Every number I re-measured reproduced. I agree with the study's own decisions (continue validating the assembly patch; hold the correction; no universal weighting; no solver, threshold or interface change). Three of my results narrow the claims and one concerns unmodified main; they are listed first.

## What the next reader should know

1. **Unmodified main, coated PEC, standard fit: the solver's gate passes while an all-row check does not.** In 11 of 11 coated-PEC controls I ran, the quality gate returned True and the all-row equilibrated backward error exceeded 1e-12 on all 361 columns of the second polarization (2.2e-12 to 7.7e-12). Three of the 11 also missed the 1e-10 field target (24, 51 and 9 angles). The solver's own sampled figure was at most 4.5e-13. This confirms the study's table and extends it to other losses, another inner placement and other frequencies.
2. **The weighted fit is not a cure for that family.** With the coating loss raised to 8.5 − 4.0i, the weighted fit missed the field target on 53 angles (1.40e-10) while passing both all-row residual checks (worst 6.2e-13). The guarded variant and direct angular solves gave the same result. At 1,056 chords it exceeded the equilibrated limit on 17 columns (1.02e-12).
3. **Width 16 never missed a limit crossing, but it is not exact.** On magnetic (ferrite) systems the fixed-stream width-16 estimate was low on 8 of 12 systems, by up to 13.6%. A magnetic system whose true condition number lies just above 1e6 could still pass. I could not build such a case (see below).
4. **The assembly patch's end-to-end gain was small on this host:** −3.8%, −4.2% and +0.3% wall time on three bodies, against the study's −10% to −12%. The local kernel saving (27–34%) and byte identity reproduced.

## Verdict per claim

| Claim | Verdict | Strength of my evidence |
|---|---|---|
| Adjacent-panel patch returns identical bytes | Confirmed | Direct: 193 calls, 26,996 panel pairs, 10 shapes of my own, zero differing arrays; 9 fresh-process field digests equal |
| Patch saves kernel time | Confirmed | Direct: 27–34% less thread CPU on every shape (4.49 s → 3.16 s in total) |
| Patch shortens the whole job | Weak | Direct: 3 alternating pairs per body; −3.8%, −4.2%, +0.3% |
| Rank-12 inner-flux correction clears the paired failures | Confirmed on the cases tried | Direct: seeds 32, 33, 34, 36 reproduced; 2 new failures of mine also cleared |
| Correction generalises | Not established | Two shapes, one material family; prototype cannot run on unequal loop counts |
| Correction should be held | Agree | Cost reproduced; no regression found, none ruled out |
| Width 16 catches the known misses | Confirmed | Direct: 0 misses on 4 crossing systems × 256 streams |
| Width 16 is reliable in general | Not established | Underestimates on magnetic systems, no crossing available to test |
| Standard fit fails residual checks on the coated PEC | Confirmed and extended | Direct: 11 of 11 controls |
| Weighted fit passes on the coated PEC | Confirmed for the study's cases; refuted as a general statement | Direct: 2 counterexamples above |
| Angular compression is not the cause | Confirmed | Direct: direct angular solves reproduce every count |

## 1 · Adjacent-panel assembly patch

Patch `touching.patch` (sha256 `f019cf83…27eee`) applied to a disposable copy of main.

**Method.** One real solve per shape on unmodified main. Every call of `_integrate_linear_touching_pairs_sk_batched` was also given to the patched module and all returned arrays were compared byte for byte. The unmodified result was always the one returned. Thread CPU time was taken in ABBA / BAAB order.

| Shape (mine unless noted) | Calls | Panel pairs | Arrays differing | Kernel CPU saved |
|---|---:|---:|---:|---:|
| 12° dielectric wedge | 8 | 1,232 | 0 | 28% |
| 12° metal wedge | 5 | 660 | 0 | 30% |
| Non-convex dart | 12 | 1,640 | 0 | 28% |
| Dielectric pair (study fixture) | 44 | 6,400 | 0 | 27% |
| Coated PEC, inner loop moved | 25 | 3,600 | 0 | 33% |
| Three unequal cores | 21 | 2,744 | 0 | 28% |
| Three small cores | 16 | 1,920 | 0 | 33% |
| Petal, ε = 400 core | 23 | 3,200 | 0 | 34% |
| Ferrite core | 23 | 3,200 | 0 | 32% |
| Magnetic body (study fixture) | 16 | 2,400 | 0 | 32% |

The wedges exercised the acute-corner rule (7 rule selections). The short-batch fallback (two pairs or fewer) ran twice.

**Fresh-process timing, standard fit, one worker, three alternating pairs.**

| Body | Unknowns | Wall before (s) | Wall after (s) | Median change | Faster pairs | Field digest |
|---|---:|---|---|---:|---:|---|
| Skewed PEC | 4,096 | 12.44, 12.97, 12.54 | 12.06, 12.18, 11.97 | −3.8% | 3/3 | identical |
| Dielectric pair | 4,096 | 13.17, 14.07, 14.68 | 13.48, 13.40, 14.61 | −4.2% | 2/3 | identical |
| Coated PEC | 3,072 | 12.78, 12.64, 13.18 | 12.84, 12.82, 12.79 | +0.3% | 1/3 | identical |

Peak RSS did not change (372, 393, 361 MiB). The operator stage fell by 0.4–0.7 s in every pair.

**By inspection.** Operation order is preserved: the same products and the same two-term sums. `sqrt(dx*dx + dy*dy)` equals NumPy's two-component norm on this host; that equality depends on the NumPy build and is not guaranteed by the language. The basis gather reads the start flag from column 0, so it assumes one flag per pair. That holds for the present caller and is not asserted.

**Tests.** 56 two-dimensional assembly and near-field tests passed on the patched tree. I did not rerun the study's full 188.

## 2 · Inner-flux self-block correction

**Method.** My wrapper applies the study's `build` and hook (copied unchanged) before the study runner records its solutions. My own dense run on unmodified main supplies the matrix, the reference fields and the all-row residual checks. Fit: guarded weighted fit, automatic angular compression, VV and HH assembled together.

| Case | Seed | HH error before | Misses | HH error after (rank 12) | Misses | Equilibrated before → after |
|---|---:|---:|---:|---:|---:|---|
| Offset ellipse, 8,832 unknowns | 32 | 1.17e-10 | 46 | 1.49e-11 | 0 | 1.7e-13 → 1.7e-13 |
| | 33 | 1.58e-10 | 82 | 3.16e-11 | 0 | 1.7e-13 → 1.7e-13 |
| | 34 | not rerun | – | 1.61e-11 | 0 | – → 1.7e-13 |
| | 36 | not rerun | – | 1.04e-11 | 0 | – → 1.6e-13 |
| | 41 (my earlier failure) | 1.34e-10 | 69 | 6.78e-12 | 0 | 1.7e-13 → 1.7e-13 |
| My oval core, 5,120 unknowns | 61 (my earlier failure) | 1.19e-10 | 51 | 3.54e-11 | 0 | 1.4e-13 → 1.4e-13 |
| | 33 | 5.46e-11 | 0 | 8.60e-12 | 0 | 1.3e-13 → 1.3e-13 |

VV fields were unchanged in every pair, as expected for a TM-only correction. Physical backward error fell in every pair.

**Variants I added.** Rank 4 on the oval, seed 61: 6.08e-11, 0 misses. Applying the correction to both polarizations: HH unchanged, VV 1.01e-11 → 9.15e-12 on the oval and 2.76e-12 → 1.94e-12 on the ellipse, at about twice the cost.

**Cost.** Ellipse: 1,192,146 extra coefficient entries and 7.6 MB of factors (both equal to the study), 5.2–5.5 s of extra CPU in the build and correction stages, peak RSS up 64–116 MiB. Oval: 481,076 entries, 3.2 MB, 3.2–3.5 s, +30 to +62 MiB.

**Limits.**
- The prototype assumes two loops with equal panel counts and corrects only the inner flux rows of one polarization. It cannot run on my unequal-count multi-core shapes, so they are untested.
- The solver's gate is evaluated before the correction. The corrected solution is not re-checked by the solver; I checked it with my dense run.
- Nine pairs, two shapes, one core material (ε = 400). No case worsened; this does not show that none can.
- The correction is a single refinement step using sampled exact entries of one block. I know of no bound on what it leaves.

## 3 · Condition-estimate width

**Method.** My estimator script on unmodified main: exact condition number by explicit inverse of the equilibrated matrix; block estimates at widths 2, 4, 8 and 16 over 256 seed streams (16 for the ferrite scan).

| System (true condition) | Width 2 low / 256 | Width 4 | Width 8 | Width 16 |
|---|---:|---:|---:|---:|
| weak_850_780 (1,012,459) | 109 | 28 | 3 | 0 |
| weak_850_772 (1,001,600) | 110 | 30 | 0 | 0 |
| petal_850_768 (1,011,132) | 111 | 28 | 1 | 0 |
| petal_850_762 (1,002,861) | 127 | 82 | 4 | 0 |
| ferrite_850_736, first system (110,795) | 249 | 215 | 176 | 128 |
| ferrite_850_736, second system (44,297) | 246 | 212 | 81 | 29 |
| gap_970_800, second system (29,199) | 253 | 250 | 199 | 132 |

For the four systems above 1e6, every low estimate was also below the limit, so those are missed crossings: width 8 missed on 3, 0, 1 and 1 of 256 streams (the study's fixed stream sees none); width 16 missed none. Streams 16–31 behaved like the rest. No estimate exceeded the true value anywhere.

**Magnetic scan.** Twelve ferrite systems (0.6, 0.85, 1.1, 1.4, 1.8 GHz; 1,600 to 4,800 unknowns). The fixed stream was low on 12, 10, 6 and 8 systems at widths 2, 4, 8 and 16. Worst width-16 ratio 0.864. Width 16 was low more often than width 8 here, so added width is not monotone protection.

**Why no width-16 miss was found.** The ferrite condition number grew roughly in proportion to unknowns (59,931 at 1,600; 110,795 at 2,944; 181,194 at 4,800). A crossing would need about 26,000 unknowns, beyond what I can invert exactly here.

## 4 · Coated PEC

**Method.** My copy of the study's fixture, plus variants: coating loss 0.3 and 4.0, the inner loop moved and rotated, 1.2 and 2.1 GHz, 704 to 1,056 chords. Standard fit on unmodified main; weighted fit on the research tree; my dense run for fields and all-row residuals.

| Control (928 chords, 1.55 GHz unless noted) | Fit | Gate | Worst field | Field misses | All-row equilibrated | Columns over |
|---|---|---|---:|---:|---:|---:|
| Study fixture | standard | pass | 1.10e-10 | 24 | 5.3e-12 | 361 |
| | weighted | pass | 3.36e-11 | 0 | 7.6e-13 | 0 |
| 704 chords | standard | pass | 1.44e-11 | 0 | 3.0e-12 | 361 |
| | weighted | pass | 1.06e-11 | 0 | 6.5e-13 | 0 |
| 1,056 chords | standard | pass | 1.66e-11 | 0 | 6.4e-12 | 361 |
| | weighted | pass | 7.07e-11 | 0 | 9.0e-13 | 0 |
| Loss 0.3 | standard | pass | 4.27e-11 | 0 | 2.2e-12 | 361 |
| | weighted | pass | 2.43e-11 | 0 | 4.6e-13 | 0 |
| **Loss 4.0** | standard | pass | 2.47e-10 | 51 | 6.3e-12 | 361 |
| | **weighted** | pass | **1.40e-10** | **53** | 6.2e-13 | 0 |
| Loss 4.0, 1,056 chords | standard | pass | 8.82e-11 | 0 | 7.7e-12 | 361 |
| | **weighted** | pass | 1.19e-11 | 0 | **1.02e-12** | **17** |
| Loss 4.0, 800 chords | standard | pass | 2.71e-11 | 0 | 6.3e-12 | 361 |
| | weighted | pass | 7.15e-11 | 0 | 5.6e-13 | 0 |
| Loss 4.0, 2.1 GHz | standard | pass | 1.09e-10 | 9 | 4.4e-12 | 361 |
| | weighted | pass | 3.96e-11 | 0 | 4.6e-13 | 0 |
| Inner loop moved | standard | pass | 2.09e-11 | 0 | 4.8e-12 | 361 |
| | weighted | pass | 2.28e-11 | 0 | 5.6e-13 | 0 |
| Inner loop moved, 2.1 GHz | standard | pass | 4.60e-11 | 0 | 4.6e-12 | 361 |
| | weighted | pass | 1.35e-11 | 0 | 6.5e-13 | 0 |
| 1.2 GHz | standard | pass | 4.84e-11 | 0 | 6.2e-12 | 361 |
| | weighted | pass | 1.64e-11 | 0 | 7.8e-13 | 0 |

Direct angular solves of the standard fit gave the same field errors and the same residual counts in the seven controls where I ran them. For the weighted fit I ran one (loss 4.0, same result), and the guarded variant there also gave 53 misses. Physical backward error passed everywhere (worst 9.7e-13, on the study fixture with the standard fit).

**Two observations.**
- The field misses are in the VV column; the residual excess is in the other polarization. In the failing standard run the VV system's all-row figures pass (physical 9.7e-13, equilibrated 3.7e-13). The residual excess and the field misses are therefore separate symptoms.
- The loss-4.0 weighted run shows that passing both 1e-12 residual checks does not secure the 1e-10 field target at a condition estimate of 44,630. In 3 of the 11 controls the weighted fit had the larger field error.

## Weaknesses of this review

- One Linux host, one NumPy and SciPy build. Nothing here speaks for Windows or macOS.
- My dense reference shares the product's assembly, so a quadrature error common to both paths is invisible.
- Byte identity was tested on 10 shapes at modest size and one basis order. The short-batch fallback ran only twice.
- Timing used three pairs per body on a shared four-core host.
- The correction was tested on two shapes of one material family.
- The coated-PEC variants all descend from one eccentric geometry.
- My first coated-PEC launch failed on a path error of my own and was rerun; no result came from it.

## Reproduction

Scripts and raw outputs: branch `claude/stoic-johnson-3i6k4f`, commit `84383ce5`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0018-review/` (`scripts/`, `out/`). Tables: `out/cells.txt`, `out/ident.jsonl`, `out/csum_wide.txt`, `out/csum_ferrite.txt`, `out/time/`. Coefficient traces (5.8 GB) were deleted after the audits. Host: Linux x86-64, 4 cores, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. No product branch was changed; the two disposable checkouts were removed.
