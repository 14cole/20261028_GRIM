# Item 1 follow-up · Common meshes for filled seams

**Use the same exterior vertices and resolve both lips.** Matching alone missed the HH level by as much as 5.73 dB. With both changes and a check on the complex difference, all 34 sampled seam and frequency combinations passed the 3 dB target in both channels. The largest discrepancies from the primary reference were 0.022 dB HH and 0.007 dB VV. The independent references themselves differ by up to 0.021 dB. The evidence supports the 3 dB decision. It cannot establish hundredth-dB accuracy in general.

The main signal is the field of the **filled seam minus the intact panel**, including removal of metal. Replacing air in an existing trench produces a different signal. [A separate test](#replacing-air-in-an-existing-trench) found one HH miss even after the prototype passed its change check.

![Worst HH and VV errors and pair times for all 34 combinations](sweep.png)

## What changed at 512

In the pinned [coarsening decision](https://github.com/14cole/20261028_GRIM/blob/fa05ec33a64eaa92e19c48f14e9de294d378a9a5/tools/GHOST/ghost_backend/twod/adaptive_geometry.py#L116-L140), the P2/P3 candidate keeps the reference counts below 512. Starting at 512, these drawings allow initial coarsening by eight. A dielectric also shortens the wavelength used elsewhere on the panel under global sizing. See `tools/GHOST/ghost_backend/twod/geometry.py` lines 2312–2339 and 3030–3077, `meshing.py` lines 12–44 and the lip grading in `geometry.py` lines 1282–1330 and 2632. The [P2/P3 check](https://github.com/14cole/20261028_GRIM/blob/fa05ec33a64eaa92e19c48f14e9de294d378a9a5/tools/GHOST/ghost_backend/twod/adaptivity.py#L356-L399) tests each whole field. A small error in either field can dominate their difference.

A has a 0.5 mm mouth. At 2.95 GHz the filled and intact reference counts were 506 and 284. At 2.97 GHz they were 512 and 285. The filled solve dropped from 538 to 105 actual panels. The intact solve grew from 308 to 309. The independent broadside HH signal rose by 0.12 dB. Automatic's error there went from −0.0046 to +3.6638 dB.

To separate the effect of the switch from the physical frequency response, [hold the frequency and intact complex field fixed](isolate.csv). At 2.97 GHz changing only the filled coarsening from eight to one took A's broadside HH error from +3.6638 to −0.0050 dB. At E 3 GHz restoring the full reference count still left a worst HH error of 9.105 dB within 30 dB of peak. Raising the threshold alone would leave the two exterior partitions different.

At A 3 GHz the skin panels touching the mouth were 3.37 and 3.61 mm long and a single panel spanned the opening. Copying those vertices onto the intact body still left the broadside HH signal 50.18% high relative to the difference peak. Extra lip panels cut the discrepancy to 0.041%. The same problem affected all looks on the narrowest seam at 3 GHz.

## Reproducible failures

Run `python paired/quick.py` from the bench root to re-evaluate the archived fields against both independent calculations and trigger two known faults. Entries give amplitude magnitude, with width |B|²/(4k) for either polarization. Depth is relative to the reference **difference** peak at that frequency in that channel. The percent column is the absolute magnitude discrepancy divided by that peak. A positive error means the answer was high. The GHOST locations above apply to both baseline failures. The shared-only variant is in [pair.py lines 51–119](pair.py#L51-L119).

| Case, channel, look | Calculation | Observed | Reference | Error dB | Depth dB | Error % of peak |
|---|---|---:|---:|---:|---:|---:|
| E 3 GHz HH 180° | Automatic | 3.19373e−5 | 1.88617e−7 | +44.574 | 42.493 | 126.324 |
| E 3 GHz HH 10° | Automatic | 1.45691e−5 | 8.08729e−7 | +25.113 | 29.849 | 54.751 |
| E 3 GHz HH 90° | Automatic | 6.77465e−5 | 2.51327e−5 | +8.613 | 0 | 169.555 |
| D 3.02 GHz VV 175° | Automatic | 0.00150577 | 0.00382219 | −8.091 | 9.003 | 21.495 |
| E 3 GHz HH 20° | Shared only | 4.89784e−6 | 2.53304e−6 | +5.727 | 19.932 | 9.409 |
| A 2.97 GHz HH 90° | Automatic | 0.000941127 | 0.000617247 | +3.664 | 0 | 52.472 |
| A 3 GHz HH 90° | Shared only | 0.000945789 | 0.000629774 | +3.532 | 0 | 50.179 |

* **HH, high confidence.** Automatic can overstate a narrow filled seam even at the peak. At E 3 GHz both whole fields passed with reported changes 0.00583 and 0.000106 dB. The HH difference peak was 129.84 dB below the intact peak.
* **VV, high confidence.** Both D runs at 3.02 GHz chose factor eight. They used 159 versus 92 exterior panels, and their reported changes were 0.0030 and 0.0659 dB. A rule that only detects opposite sides of 512 would miss this case. The VV difference peak was 82.36 dB below the intact peak.
* **Shared mesh alone, high confidence on the prototype.** HH missed 3 dB at all 37 angles on each of six case-frequency pairs. All six failed the check on the difference. That check also refused accurate results.

Using inches changed the A and E 3 GHz and D 3.02 GHz filled-minus-intact results by at most 0.0000035 dB. Refining the lip target to width/128 changed A and D levels by at most 0.0011 dB. After that tighter target fell back on E, refining its outer skin at width/32 changed the results by at most 0.000040 dB. [Control results](checks.csv) and [whole-field comparisons](audit.log) are retained.

## What was sampled

Each body is a finite rectangular PEC cross section centered at the origin. A rectangular groove opens flush on the upper face at horizontal offset x. The intact drawing retains the lip vertices. All lengths are in millimeters. Fills have constant relative permittivity as listed, relative permeability 1 and positive-time convention. These are engineering test dimensions and illustrative materials. No measured specimen or service history is assumed.

| Case | Panel | x | Width × depth | Relative permittivity | Frequencies in GHz |
|---|---|---:|---|---|---|
| A | 620 × 95 | 27 | 0.5 × 10 | 3.1 − 0.09i | 2.9, 2.95, 2.97, 2.975, 3, 3.05, 3.5 |
| B | 180 × 64 | 7 | 1 × 22 | 3.1 − 0.09i | 1, 1.85, 1.93, 2, 3 |
| C | 620 × 95 | 27 | 3 × 14 | 4.5 − 0.18i | 2.4, 2.5, 3 |
| D | 1,115 × 152 | 0 | 0.5 × 1 | 3.1 − 0.09i | 2.98, 3, 3.02 |
| E | 620 × 95 | 27 | 0.1 × 4 | 3.1 − 0.09i | 2.95, 3, 3.05 |
| F | 210 × 28 | 98.25 | 1.5 × 3.4 | 4.35 − 0.025i | 8, 8.5, 9 to 11 by 0.25, 11.5, 12 |

B samples a strong VV response near the quarter-wave scale. Its peak relative to the intact peak rose from −40.19 dB at 1 GHz to −13.80 at 1.85 GHz and fell to −20.75 at 2 GHz. F leaves just 6 mm of metal beyond the right lip. Its strongest sampled VV level relative to the intact peak occurred at 9.75 GHz. F was frozen after seeing A–E results. No retuning on F.

Angles run from +x to −x through broadside +y in 5° steps. HH and VV refer to GHOST's scalar Ez and Hz cases. All 2,516 primary samples passed both reference gates. There were 1,554 on the original sweep and 962 on F. The deepest looks were 49.38 dB down in HH and only 16.31 dB down in VV. VV performance 40 dB down remains unknown.

| Method | Pairs with output | Worst HH dB | HH misses over 3 dB | Worst VV dB | VV misses over 3 dB |
|---|---:|---:|---:|---:|---:|
| A–E separate Automatic | 21/21 | 44.574 | 230/777 | 8.091 | 4/777 |
| A–E copied exterior, first attempt | 20/21 | 5.727 | 222/740 | 0.017 | 0/740 |
| A–E copied exterior, global retries and check | 15/21 | 0.036 | 0/555 | 0.013 | 0/555 |
| A–E copied exterior, graded lips and check | 21/21 | 0.022 | 0/777 | 0.007 | 0/777 |
| F separate Automatic | 13/13 | 1.310 | 0/481 | 0.020 | 0/481 |
| F copied exterior, first attempt | 12/13 | 0.170 | 0/444 | 0.020 | 0/444 |
| F copied exterior, graded lips and check | 13/13 | 0.0015 | 0/481 | 0.0049 | 0/481 |

Within 30 dB of the original HH difference peak, 181/693 Automatic values missed by over 3 dB on eight pairs. Matching alone missed 192/660 on six pairs. All 693 passed with matching and graded lips. The half-degree repeat at A 3 GHz found a deeper Automatic error of −18.578 dB at 172.5° (1.60014e−6 versus 1.35856e−5), 33.34 dB down, 1.899% of peak. Graded matching passed all 722 samples on that cut with maximum discrepancies 0.00522 dB HH and 0.00308 dB VV. The denser cut includes the original 37 looks and is reported separately.

[Per-angle data](angles.csv) · [20, 30, 40, 60 dB and full cuts](summary.csv) · [Individual frequencies](by_frequency.csv) · [Attempt outcomes](availability.csv) · [Reference checks](references.csv)

## Prototype and proposed first step

1. Apply only to a specified pair of aligned drawings with a known correspondence. Build the filled shape normally. Keep the actual ordered nodes, including marks at both lips. With global material sizing, equal coarsening factors need not give equal spacing.
2. In [lips.py](lips.py) subdivide only the terminal panel on each of the three rays meeting a lip, along the skin, mouth and interior wall. Split a one-panel mouth in half first. Insert nodes geometrically by thirds to a first length at most `max(width / 32, 1 micrometer)`. The target is floored. A final third can be shorter. This is an empirical choice from the observed resolution of the mouth.
3. In [pair.py](pair.py) copy the actual exterior nodes onto the intact contour, including across the mouth. Build the materials, region data and operators afresh. Compare both oriented edge sets bit for bit after sorting, at each degree. Preserve both full-field certificates. Refuse incompatible degrees, h retries or fallbacks as a common pair.
4. Form complex differences at both degrees before computing dB. Require each channel to change by at most 1.5 dB inside the top 40 dB of the P3 difference and by at most 1% of its peak in complex amplitude anywhere. If needed, repeat both runs with maximum coarsening 4, 2, then 1. Withhold the result if none qualifies. This is an empirical warning test. An accurate P3 result can fail it, and the two degrees can share an error.

Thirty of 34 pairs qualified on their first graded attempt. C 2.5 and F 9.5 GHz needed a restart because the filled solve did extra h refinement. A 3.5 and C 3 GHz failed the difference check despite accurate first attempts. All four passed with a cap of four. Matching without lip grading and with all attempted global retries left D and E without a qualifying pair at every original frequency. No adjustment to a gate followed these results.

**Proposal for the GHOST session.** First add E at 3 GHz and D at 3.02 GHz as fixed numerical regression cases using the stored reference fields. Then try an opt-in paired path for a flush rectangular seam. Keep the gridding localized and verify the actual exterior correspondence. A production implementation would pass explicit meshes into the solver. The bench uses process-local hooks, requires the six aligned exterior primitives and is unsafe for concurrent threads in the same process. No GRIM change, dependency, default or output-format change was made.

The finer lip panels have a cost in conditioning. In E at 3 GHz the filled estimate rose from 1,237 to 346,118. At 2.95 GHz it reached 473,694. Width/128 at E 3 GHz triggered a fallback instead of an eligible P2/P3 pair. This is evidence against adopting ever-finer grading without an explicit refusal path. The experiment does not validate raising a condition-number limit.

## Cost

**Expect a penalty on small filled bodies and a possible saving when the filled body coarsens.** The prototype makes the intact mesh follow the filled mesh. At A 2.95 GHz the intact count grew from 308 to 536 and total pair time rose from 6.41 to 8.69 s. At 2.97 GHz the intact count fell from 309 to 119 and pair time fell from 2.52 to 1.81 s. The largest relative increase in the sweep was C at 2.4 GHz, from 6.48 to 10.91 s. Even above the cutoff D at 3.02 GHz cost 22% more. The trade depends on the two original meshes.

| Set | Pairs | Automatic s | Graded pair s | Change | Peak MiB old / new |
|---|---:|---:|---:|---:|---:|
| A–E | 21 | 73.17 | 78.94 | +7.9% | 280 / 295 |
| F holdout | 13 | 40.99 | 26.72 | −34.8% | 227 / 154 |
| All 5° cases | 34 | 114.16 | 105.66 | −7.4% | 280 / 295 |
| Filled reference below 512 | 9 | 35.37 | 49.24 | +39.2% | 280 / 295 |
| Filled reference at least 512 | 25 | 78.79 | 56.42 | −28.4% | 276 / 168 |
| A 3 GHz, 0.5° | 1 | 4.23 | 2.71 | −36.0% | 192 / 134 |

At A 3 GHz with 37 looks, separate Automatic took 2.77 s. Sharing the exterior alone took 1.55 s and failed the 3 dB target. Trying successively denser global meshes up to the first passing check cost 14.12 s in total and reached 548 and 535 panels. The graded pair passed in 1.90 s with 134 and 119 panels. This is a favorable example. Across the 34 pairs the total including fresh Python processes was 142.37 versus 133.69 s. The savings on F outweigh the extra cost on A–E in this particular mix.

All costs come from fresh serial pairs run in turn on the same logical CPU of a Linux Xeon Platinum 8573C VM, with one assembly thread, one BLAS thread, a four-CPU quota and a 16 GiB memory limit. No other experiment was running. The extra frequencies use the same workers. Seconds include generating and parsing both drawings, solving both polarizations, all retries, checking the two whole solutions, computing the difference, checking it and saving fields and metadata. The baseline records the difference check for comparison without requiring it to pass. `wall_s` also includes Python startup, imports and teardown. RSS is peak worker memory. The reported totals sum complete one-frequency pairs. No matrix reuse across frequencies or methods. Each was measured once, so small time differences may reflect load. These are backend times, excluding GUI, Assembly and downstream file processing.

[All measured costs](timings.csv) · [Primary serial log](timing.log) · [Remaining serial log](balance.log). The time stamps inside `raw` and `lip32` include concurrent screening and are excluded from every timing claim. A replay-only refusal is recorded as such, with no price claimed for a successful answer.

## Independent checks and limits

The [spectral element reference](fem/README.md) condenses a tensor-product discretization with stretched absorbing regions. The [boundary reference](boundary/README.md) uses rectangular exterior layers, local Fourier–Bessel expansions and aperture modes. Both evaluate the aperture reaction directly instead of subtracting two large whole fields. Neither imports GHOST. They share the rectangular physical model and the reciprocity identity. Their discretizations and field evaluations differ.

For every scored look require the final two element orders to agree within 0.10 dB and 1% locally in complex amplitude. Require the final two aperture orders to agree within 0.10 dB and 0.5% locally. Also require independent levels within 0.20 dB. Use spectral order 6 with fourth-order grading for the primary value, and 320 modes for the cross-check. Across all main angles the last changes were below 0.0123 dB and 0.0012 dB respectively. The two final methods agreed within 0.0205 dB. Discrepancies with the prototype down at this scale are reference dependent. Both independently support the 3 dB decision.

Known checks include separated waveguide admittances within 0.00056% at high order, a shallow rectangular air recess against its leading plane solution within 0.132%, direct open-notch integration for D, a separate PEC rectangle check for B, coordinate scaling and a second exterior stretching prescription. The intact D reference near a VV null at 3 GHz did not converge in local complex amplitude. The direct aperture difference did. No subtraction of two reference whole fields was used to score it.

[quick.py](quick.py) intentionally moved one exterior vertex by 1 micrometer. The shape check rejected it. A separate injected 1% of peak in the direction of A's weak end-on HH amplitude changed it by 7.358 dB and tripped the 3 dB test. Both reference solvers also caught their individual 1% gain faults. [Quick log](quick.log) and [full audit](audit.log). The repeated timed results agreed with the corresponding screening levels to numerical precision.

## Replacing air in an existing trench

[air.py](air.py) compares the filled and air-filled trenches with the same explicit dielectric interface and all nine primitives matched. It uses the same graded settings as the accepted filled-minus-intact run. It checks the two references anew, subtracting their own air and filled aperture responses. It does not assume that convergence of the larger responses resolves this smaller difference. [These results](air.csv) are diagnostic. A bare notch drawn without an explicit interface would need its own check.

At E 3 GHz in meters, HH at 0° was **4.201 dB low**, |B| = 3.17451e−13 versus 5.14927e−13. That is 40.983 dB below the filling-only peak and 0.3425% of that peak in magnitude error. The two independent results agreed within 0.022 dB across that HH cut. The peak was already 242.63 dB below the intact peak. The angle falls just outside the 40 dB comparison, and a point that weak can pass a 1% peak test. [pair.py lines 121–128](pair.py#L121-L128) returned true. Changing the input units to inches gave +1.045 dB at the same angle. Width/128 fell back. High confidence that this particular subtraction is unstable, limited evidence about its practical observability or the exact mechanism. It does not justify a blanket 3 dB assurance for filling alone. None of the 37 E VV differences met both reference gates in this separate check.

At A 3 GHz the filling-only HH peak was 186.68 dB below the panel peak, yet the observed discrepancy was under 0.006 dB. Near the B resonance the filling-only VV peak reached −13.28 dB relative to the panel at 1.93 GHz. That signal may matter for a material comparison. The changes near B 1 GHz and D 3 GHz tripped the prototype's check even though all their resolved level errors were below 0.019 dB. See the [air run log](air.log) including the failed refinement.

## Reproduction

Use the sibling `grim` checkout at `fa05ec33a64eaa92e19c48f14e9de294d378a9a5` and environment commands in the [bench README](../README.md). Leave the working directory at the bench root. The [frozen plan](PLAN.md) records the A–E cases, the first result motivating lip subdivision, the F holdout and supplemental controls. The initial A threshold forecast was corrected to the measured 2.95 to 2.97 GHz interval. The limits stayed fixed.

```sh
python paired/quick.py
python paired/run.py E 3 --method automatic
python paired/run.py E 3
python paired/run.py D 3.02
python paired/run.py A 3 --step 0.5
```

Fresh single-pair runs write new `paired/rerun-*` directories only. To recompute all data from source use a separate copy of bench without the archived output directories. Drivers for the longer runs may resume from saved files. For A–E follow the two reference READMEs, then run `python paired/study.py`, `python paired/run_lips.py` and `bash paired/controls.sh`. F uses `python paired/holdout.py` with `fem`, `boundary` and `ghost` in turn. The F expansion circle is 0.48 of the available edge distance to clear the opening. Then run `python paired/air.py`. Run `timing.py` and `balance.py` inside paired, serially on one quiet CPU. The recorded runs used `taskset -c 4`. To rescore the archives without performing any new solves use the following.

```sh
cd paired
python score.py
python isolate.py
python audit.py
python plot.py
```

## Not checked

Continuous bands between samples, finite seam length, oblique incidence along a seam, round bodies, measured targets, dispersive sealants, curved skins, multiple or intersecting seams, explicit positive N, dissimilar exterior drawings, deeper VV nulls, multithreaded production scheduling, Windows and application-wide sweep times. The cost of a reusable production mesh API and physical visibility against manufacturing variation remain unknown.
