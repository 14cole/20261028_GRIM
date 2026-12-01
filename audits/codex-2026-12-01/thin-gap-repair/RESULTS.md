# Thin-gap repair validation

**Decision. PR 11 is ready for independent review.** The revised local frame fixes translation-sensitive failures on qualified panel pairs. The explicit electrical-length check prevents previously observed wrong returns outside the supported range. Keep the broader Compressed assembly speed study closed.

| Item | Revision |
|---|---|
| Shipping baseline | `394f782` |
| Production candidate | `codex/ghost-thin-gap-calibrated-frame-2026-12-01` at `31b5c37` |
| Claude's frozen fixtures and reference integrals | `claude/stoic-johnson-3i6k4f` at `5258c06` |
| Windows validation checkout | `226e327`, same production files as the candidate |

## What changes for a user

A translated, tightly spaced mesh can now complete in cases where the numerical integrator previously refused, consumed excess memory or returned an inaccurate derivative block. The calculation uses a local frame built from the stored endpoints. The same compiled library handles the integration. The NumPy fallback uses the same frame.

One observable change applies to deliberately coarse meshes. When the thin-gap routine receives a pair for which the longer panel exceeds the existing `|k|L = 3` calibration in the evaluated medium, the solve reports the two panels to refine. The modulus includes material loss. The ordinary GUI retains its density floor. The shipped exploratory runner can reach the guard. Using its geometry mode on a literal 4 m by 0.01 m conductor, both Dense and Compressed requests exported a result at `|k|L = 2` and refused at 30 before export. At both lengths 44 pairs reached the routine in the first batch. Geometry far from the origin cannot recover precision already lost when the input coordinates were stored.

## Direct numerical checks

On Linux, I ran all 995 of Claude's fixtures independently through the candidate's compiled and NumPy paths, with the original per-process bounds. Both paths gave identical statuses on all 995 cases and bit-identical blocks on all 430 successful calls. The 439 electrically qualified pairs produced 430 returns and nine convergence refusals. All 430 returns agreed bit-for-bit with the archived unconditional-frame control. Each passed the planned block rules. Among 10,176 individual moments above the significance threshold, the worst relative error was 2.48e-12 for S and 6.74e-9 for K against a limit of 1e-8. Shuffled batches returned every successful pair again, with maximum absolute difference 1.74e-18. Eighty-nine of the qualified returns had failed to finish successfully in Claude's archived stock comparison.

All **556** over-limit pairs refused before integration. This includes every one of the 15 known long-panel failures under Claude's original block criterion. Of the 556, 221 were nominal five-wavelength fixtures, 241 had nominal real-part kL of 3 with complex modulus above 3, and 94 nominally sat at 3 but the stored endpoints put them just over. This accounts for the lower count of successful returns compared with the earlier unconditional-frame prototype. The limit follows shipping mesh qualification, including the scalar norm at the rounding boundary. No sweep process timed out or exhausted its resource cap.

All eight repository tests passed on Linux and Windows Server 2022, including the compiled-library and forced-NumPy tests. The bounded stock comparison failed on the added regression cases. A direct Hankel quadrature provides an independent reference for the translated end-to-end cases. The new tests exercise selected signs, both panel-length orderings, lossy wavenumbers, a mixed-length batch, the electrical-length boundary and near-contact controls. Extremely close genuinely unresolved inputs can still refuse. No field-accuracy target has been inferred from these checks.

## Coated body and the TM target

The 511-panel, 2,374-unknown fixed P3 job completed on the candidate, including four affected pairs in two calls. I reran the same mesh after replacing every admitted block with Claude's independently graded reference quadrature. The peak-normalized differences in the complete 180-angle fields were **8.01e-14 TE and 8.66e-15 TM**. The candidate's error against the independent field reference was 8.60e-8 TE and 1.04953e-6 TM. Replacing the blocks leaves the TM miss in place. On the 621-panel control the TM error fell to 4.09e-8 and the stock and candidate fields were bit-identical. The coarse-mesh miss therefore falls outside the effect of the changed integration on this fixture.

## Complete-job cost where the repair runs

Five 14 cm lossy dielectric strips at 2 GHz provided 210 panels, 420 unknowns, and 180 monostatic angles for both polarizations. Each version used the native library and passed the solve quality gate on the submitted P1 mesh. Instrumented jobs counted **5,632 evaluations** in four thin-gap batches spanning the air and dielectric wavenumbers, or 1,408 distinct unordered physical pairs. Timing used separate uninstrumented processes. An independent process recorded peak RSS for the process tree every 10 ms. The parent and child shared one pinned logical CPU. The measured sequence consisted of four alternating pairs.

| Pinned Linux run | Stock median [min, max] | Candidate median [min, max] |
|---|---:|---:|
| Complete wall time, seconds | 25.71 [25.23, 30.16] | 26.83 [25.30, 28.00] |
| Peak process-tree RSS, MiB | 99.27 [97.32, 101.10] | 100.59 [97.34, 101.22] |

The median time rose 1.11 seconds (4.3%). The candidate was faster in two matched pairs and slower in two. A modest cost remains possible. Neither the size nor the direction generalizes from four repeats. The largest peak-normalized field differences vs stock were 1.77e-13 TE and 1.59e-13 TM. These data support a numerical reliability repair.

On Windows Server 2022 with the release-pinned packages and the shipped DLL, the same five-strip job also processed 5,632 evaluations. The full complex fields agreed with Linux stock to 1.53e-13 TE and 1.51e-13 TM. The exploratory rejection and the in-range successful export both reproduced on Windows. This was a hosted Windows VM. A physical 32 GB desktop remains untested. The Linux runner had a 16 GiB cgroup limit. [Windows run and log](https://github.com/14cole/20261028_GRIM/actions/runs/46680770972)

## Handoff

Review the focused production diff, verify the normal-component signs and boundary checks independently, then try one held-out geometry before opening the measured results. Four fixture classes here cover the observed issues, but they do not settle cost for every geometry or accuracy for every nearly coincident boundary. No change to Dense/Compressed selection or to the GUI is proposed. [Draft PR 11](https://github.com/14cole/20261028_GRIM/pull/11) · [Reproduction commands](REPRODUCE.md) · [Copyable Claude handoff](HANDOFF_TO_CLAUDE.txt)

The two ZIPs contain the raw result arrays and per-run records. The Windows ZIP retains the original GitHub artifact digest and remains available here after its Actions retention period. The Linux archive includes the pinned benchmark series, with the identical literal five-strip geometry stored once. See `ARCHIVES.json` for checksums and file counts.
