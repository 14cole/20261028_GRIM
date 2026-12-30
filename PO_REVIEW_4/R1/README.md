# R1 · Joint cutoff across frequency lists

**Use the same sequence of contact probes up to each cutoff. This removed 99 changes over 3 dB in 3,456 targeted comparisons, including 20 missed by the Round 3 fix. A separate shadow test still moved by 0.162 dB.**

[Proposed diff](cutoff.patch) · [Stock levels](evidence/stock_levels.csv) · [Round 3 levels](evidence/round3_levels.csv) · [Patched levels](evidence/candidate_levels.csv) · [Every case by polarization](evidence/summary.csv) · [Counts by depth](evidence/depth.csv)

Run `bash PO_REVIEW_4/R1/run.sh` from the review root on Linux with the GRIM dependencies, pandas and Matplotlib. The command checks the source against `c7edff98ee165cc1e925faa015015b7656e497e1`. It applies the patch to temporary copies of two files and injects the resulting class into the solver in memory. No application files change.

Codex built the tests and reference outside GRIM. The same frequency solved alone is the reference for its value in a longer list. The required change is exactly 0 dB. The regression tolerance is 0.000001 dB. Absolute electromagnetic uncertainty is unknown. Every signed difference is batch minus alone for that implementation. Depth is below the sampled peak of the standalone cut at the same geometry, frequency, elevation and polarization. The standalone levels matched across all three implementations in the 3,456 comparisons. The [scorer](score.py) verifies both previous implementations against the archived 2,232 Round 3 pairs to 0.00000001 dB.

## What went wrong

Stock [Joints._feet](../../GRIM_Backend/po/calculation/joints.py#L253-L284) probes at doubling distances and clips the last probe to the furthest reach. Adding a longer wavelength changes that endpoint. The final bisection can then end just beyond the original cutoff. [Round 3](../../PO_REVIEW_3/R5/trial.py) checked each cutoff inside the final bisection bracket. This requires a bracket to exist.

The 1 mm lip in the pilot covers distances 8.835 to 9.835 mm down the vertical side. At 3.4 GHz the last probe at 8.838835 mm detects contact. Adding 1 GHz permits successive probes at 5.92 and 11.84 mm. Both miss. The effective rim goes from 0.770 to 110.000 mm even with the Round 3 fix.

The patch keeps the doubling distances and adds **every possible** interpolation rung cutoff in range, including rungs absent from the requested list. Extending the reach appends probes. For a fixed input point, a previously detected contact therefore retains its first hit, bisection bracket and gap. The tolerance and contact predicate stay fixed. Merely testing the requested cutoffs would allow an inserted frequency to change that bracket.

[Stock contact](evidence/stock_contact.csv) · [Round 3 contact](evidence/round3_contact.csv) · [Patched contact](evidence/candidate_contact.csv). Seam length and low-step lift are weighted by the interpolation shares at the target frequency. On A and C at −60 μm the Round 3 lift still moved by −1.419 and −1.599 μm respectively, with zero field change. The patch removed both drifts.

[Controlled predicate tests](bracket.py) span six body extents from 0.037 to 9.3 m and every pair of the nine distinct effective cutoff distances from a 501-frequency grid at 1–10 GHz, including the size floor. Four continuous contacts and three short intervals per pair include the cutoff itself and adjacent floating-point values. Of [1,512 classifications](evidence/brackets.csv), extending the scan changed 825 on stock, 375 on Round 3 and zero on the patch. On both older versions 194 additional contacts kept their classification but changed foot and gap. The patch retained both. Each test evaluates both sides identically and scores one side.

## Field checks

Two closed bare-metal solids, 24 triangles, one worker, one bounce except R8 auto. Azimuth runs from 0° up to but excluding 360°. Added frequencies are lower than the target. These are selected boundary cases and include repeats under different settings. Their miss counts cannot estimate prevalence in daily use.

| Test | GHz | Elevation | Azimuth increment | Stock VV >3 dB | Stock HH >3 dB | Round 3 >3 dB | Patch >3 dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| R8 one bounce | 3.4 | 40° | 2° | 12/180 | 6/180 | 0 | 0 |
| R8 auto | 3.4 | 40° | 2° | 10/180 | 6/180 | 0 | 0 |
| A | 7.0 | 33° | 10° | 3/252 | 15/252 | 0 | 0 |
| B | 1.8 | 47° | 10° | 0/252 | 18/252 | 0 | 0 |
| C | 9.8 | 25° | 10° | 3/252 | 6/252 | 0 | 0 |
| Pilot | 3.4 | 40° | 2° | 20/180 | 0/180 | 20 | 0 |
| D, D_more, E, F, G, between | 2.3–9.3 | 21–50° | 5° | 0/432 | 0/432 | 0 | 0 |

The [Round 3 A–C geometries](../../PO_REVIEW_3/R5/README.md) retain all seven offsets of −60, −6, −1, 0, +1, +6 and +60 μm and add 1.11 GHz. Other cases add 1 GHz. D_more also adds 1.8, 3 and 5.5 GHz. The [new controls](fields.py) replace one block by a thin lip. D, E, F and G use thicknesses 0.68, 0.43, 0.37 and 0.45 mm, respectively, changes in taper and dimensions, and reversed right-hand diagonals. They independently check the pilot fix. Their maximum stock discrepancies were 0.438, 1.049, 0.617 and 0 dB, respectively. Round 3 retained the first two. No 3 dB gains or losses on these four. Across the main set 2,304 stock and 792 Round 3 discrepancies exceeded the tight tolerance. The patch maximum was 2.85 × 10⁻¹⁴ dB or less. No losses.

| Case | GHz | Az / el | Pol | Alone, dBsm | Stock batch, dBsm | Signed change, dB | Below peak, dB | Patch batch, dBsm |
|---|---:|---|---|---:|---:|---:|---:|---:|
| R8 auto | 3.4 | 144° / 40° | HH | −47.301 | −53.597 | −6.296 | 35.191 | −47.301 |
| B at cutoff | 1.8 | 0° / 47° | HH | −46.146 | −34.129 | +12.017 | 35.762 | −46.146 |
| Pilot | 3.4 | 16° / 40° | VV | −39.327 | −44.769 | −5.442 | 26.415 | −39.327 |
| E | 2.3 | 355° / 43° | HH | −31.013 | −32.062 | −1.049 | 20.931 | −31.013 |

Stock changes over 3 dB in successive 10 dB depth bands from 0 to 80 dB were 0/659, 12/1,140, 44/1,229, 32/374, 6/45, 2/2, 0/4 and 3/3. The patch had zero in every band. The shaded range in the signed plots is ±3 dB.

![Levels and changes versus azimuth on R8 automatic, the pilot and E](evidence/contact.png)

![Levels and changes at the cutoff on A, B and C](evidence/previous.png)

## What the patch leaves open

* **Physical step.** Raising the actual step by 1 μm from the cutoff still changed [15/216](evidence/jump.csv) standalone values by over 3 dB [across depth bands](evidence/jump_depth.csv). B, 1.8 GHz, 0° azimuth, 47° elevation, HH moved from −46.146 to −34.130 dBsm, +12.016 dB, starting 35.762 dB below peak. This is the discontinuous joining rule. Neither level is an independent physical reference. [Azimuth cuts](evidence/jump.png).
* **Contact between probes.** The control called `between` covers 7.5–8.1 mm. Even the added probes at 6.250 and 8.839 mm miss it. All versions agree on a full 110 mm rim. A stable result can still miss real contact.
* **Shadow.** [A separate test](shadow.py) moves the step to 13 mm and adds a third solid above the assembly. The longer wavelength alone can make the solver split the rim into four pieces. Visibility now samples different locations. With 36 triangles, 3.4 GHz, 220° azimuth, 28° elevation and VV, stock and patch moved from −41.424 to −41.261 dBsm, +0.162 dB, 30.313 dB below peak. With 5° increments and elevations 8°, 28° and 50°, 68/432 comparisons exceeded the tight tolerance and zero exceeded 3 dB on both versions. Removing the blocker restored agreement on all 432 controls. [Levels](evidence/shadow.csv) · [Depth counts](evidence/shadow_depth.csv) · [Cuts](evidence/shadow.png).

## Cost and regression checks

The [timing replay](evidence/timing.csv) uses a fresh Linux process per method, one warm-up then five runs of the R8 two-frequency one-bounce job. Median CPU seconds were 1.047 stock, 0.980 Round 3 and 1.023 patched. Median elapsed seconds were 1.053, 0.982 and 1.034. Peak process RSS was 105.45, 105.22 and 104.88 MiB. The differences are within run variation. Extra contact work is real. The synthetic extended scans averaged 14.90, 15.87 and 29.20 vectorized contact calls, respectively. Large joint-heavy assemblies may cost more.

The [15 unchanged Round 3 R2 tests](../../PO_REVIEW_3/R2/README.md) ran with just this patch. The [strict result](evidence/strict/observations.json) changed only the joint test to pass. All seven controls passed. Seven independent failures remain on outline, edges, mixed impedance, transfer, diagonal flips, reflection and rotation. The wrapper requires this exact outcome and preserves the strict failure report.

[Cross-check on the newer outline submission](../R1_new) · [Separate physical-height test](../R3)
