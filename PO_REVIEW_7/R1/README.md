# R1 · Retest the visibility correction on slotted walls

**All 354 previous frequency-list shifts, including eight over 3 dB, disappeared on 41aabfea. A separate coated-edge table still lets a zero-impedance row change another frequency.**

[Old and new levels](levels.csv) · [New meshes and frequency orders](challenge.csv) · [Precision](precision.csv) · [Coated levels](metal.csv) · [Totals](totals.csv) · [By case and polarization](summary.csv) · [Depth](depth.csv) · [Gains and losses](gains.csv) · [Cost](timing.csv)

Codex built the controls, extra meshes and coated-edge trial outside GRIM. The public [joint and slot submission](https://github.com/14cole/20261028_GRIM/commit/ca779e923abd5bd064c0163e2d32c6aa815bff30) is included in [41aabfea](https://github.com/14cole/20261028_GRIM/commit/41aabfea436872bfef0e7a5c8cd0489cd7363c6a), which also changes when curved ray tubes split. I tested unmodified code from Git archives. The [Round 6 records](../../PO_REVIEW_6/R1) provide the earlier 596312f7 fields and the isolated-height calculations.

For a frequency run alone versus in a list, the expected change is zero. For the weighted control, the numerical baseline is a sum of fields from single-height calls. Neither comparison determines physical uncertainty. All plots use 72 azimuths from 0° through 355° by 5° from +x toward +y, elevation up from the waterline, VV and HH. Levels are 10 log₁₀(4π |F|²) dBsm. Each signed difference subtracts the indicated reference. Depth uses the largest reference level in that cut at that polarization. Shifts exceed 0.000001 dB in magnitude and misses exceed 3 dB. All thresholds use unrounded levels, including weak returns. Repeated orders, meshes and bounces count separately.

## Same mesh and frequency, different list

A slotted wall can hide a ray from the nominal point, let it escape from the next height and hide it again from a higher one. In 596312f7 the first clear lift made the rest clear. A height with zero weight at the requested frequency could change its return. [The revised loop](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/mesh_estimate.py#L1243-L1255) evaluates each height and multiplies the resulting visibility pattern by the interpolation weights.

| Repeated set | Levels | Earlier shifts | Earlier misses | Current shifts / misses | Azimuth plots |
|---|---:|---:|---:|---:|---|
| Basic prisms, 3.4 GHz | 864 | 70 | 0 | 0 / 0 | [Base](base.png) |
| Selected weak minimum, 3.387 GHz | 864 | 180 | 6 | 0 / 0 | [Selected](selected.png) |
| Ringed bodies, one bounce, 3.4 GHz | 1,008 | 56 | 1 | 0 / 0 | [Rail](rails.png) |
| Ringed bodies, automatic bounces, 3.4 GHz | 576 | 48 | 1 | 0 / 0 | [Automatic](auto.png) |
| Separate lifts at 5 GHz, one bounce | 1,152 | 86 | 0 | 0 / 0 | [Weighted](single.png) |

The first four rows compare grouped minus standalone, each revision against itself. [Dimensions and exact lists](../../PO_REVIEW_6/R1/rigs.py) are unchanged. Earlier misses were all VV, two 30–40 dB down, one 50–60 and five 60–70. The eight gains had no losses. The new grouped and standalone complex amplitudes agreed exactly in these runs. Changing revision left the one-bounce standalone levels unchanged. At automatic bounces the largest standalone difference between revisions was 0.425 dB. The separate-lift control compares 5 GHz with a reference that weights fields computed one height at a time. The largest current difference there was below 8 × 10⁻¹⁵ dB.

| Case · triangles · GHz · az / el / pol | Earlier reference → grouped, dBsm | Earlier Δ / depth, dB | Current reference → grouped, dBsm | Current Δ / depth, dB |
|---|---:|---:|---:|---:|
| Picked · 84 · 3.387 · 15° / 9° VV | −66.990 → −55.452 | +11.538 / 65.021 | −66.990 → −66.990 | 0 / 65.021 |
| F, one · 804 · 3.4 · 350° / 8° VV | −30.147 → −25.029 | +5.118 / 33.319 | −30.147 → −30.147 | 0 / 33.319 |
| F, auto · 804 · 3.4 · 350° / 8° VV | −29.555 → −24.284 | +5.271 / 33.184 | −29.689 → −29.689 | 0 / 33.318 |

The E geometry also generated a NumPy invalid-multiply warning in the submitted joint search at joints.py line 322. Its list comparison passed. See the [joint study](../R2).

## New orders, duplicates and octave boundaries

[New cases](challenge.py) · [Ascending and descending](lists.png) · [Changes by revision](versions.png) · [Two-hertz comparisons](octaves.png)

G and H use the [Round 6 ring and rail construction](../../PO_REVIEW_6/R1/README.md). I uses the [slotted prisms](../../PO_REVIEW_5/R5/slot.py). All three are separate from the meshes that exposed the earlier failure.

| Case | Triangles | Definition, mm | Elevation | Bounces |
|---|---:|---|---:|---|
| G | 444 | 18 sides, R 38, W 138, X 21, h 6.1, full gap 2.1 | 9.5° | Automatic |
| H | 684 | 30 sides, R 57, W 116, X 26, h 6.7, full gap 2.2, reversed diagonals | 8.5° | One |
| I | 84 | Barrier at 18, width 153, full gap 1.88, steps 2.84000035 and 5.2800004, reversed diagonals | 10.5° | One |

For each mesh I computed nine standalone frequencies, the ascending and descending lists, and a 12-entry permutation with three repeated entries. The frequencies were 3.4, 5 and 9.6 GHz plus 1 Hz on either side of the frequencies where k reaches 32, 64 and 128 rad/m, about 1.526830451, 3.053660902 and 6.107321804 GHz. The duplicated list is an internal field routine test. For each admissible height I separately recomputed the field at unit weight and combined these using the band's original weights. A zero-height call carries the remaining weight where appropriate.

The three lists on each mesh produced **12,960 comparisons with standalone fields and no changes**, including 3,888 each in ascending and descending order and 5,184 with repeats. The weighted controls agreed within 2.14 × 10⁻¹⁴ dB over 3,888 levels. Keeping the actual heights without rounding changed none of these levels.

Two frequencies that straddle an octave boundary need a different interpretation. On G, 35° / 9.5° HH, going from 6.107321802823286 to 6.107321804823286 GHz moved the 41aabfea level from −44.448 to −46.007 dBsm (−1.559 dB, 49.282 down). Both runs matched their respective single-frequency fields. The 1,296 two-hertz comparisons had no shifts over 3 dB. The largest absolute shifts on the one-bounce controls H and I were under 0.000011 dB. On ca779e92 the same HH pair changed by −0.000000228 dB, with all G pairs below 0.000001 dB in magnitude. The only solver change from ca779e92 to 41aabfea was the [power-of-two tube splitting rule](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/mesh_estimate.py#L880-L885). That identifies a numerical jump at a split boundary. A two-hertz frequency change is not an exact invariance law, so these comparisons are listed separately. Neither the prior nor the new split rule supplies a physical reference.

The [challenge table](challenge.csv) uses five pairs of comparisons. In lists, before and after mean ascending and descending, each against standalone. In shuffled, they are ascending and permuted at the matching position. In lifts, they are unrounded and submitted heights against the weighted single-height control. In versions, the two differences are ca779e92 minus 596312f7 and 41aabfea minus ca779e92 on the ascending list. In octaves, the reference is the lower frequency and the comparison uses the higher one at ca779e92 then 41aabfea. The frequency column gives the lower frequency. The tables retain the full azimuth cuts for every frequency.

## What the visibility change itself moved

The [isolation run](isolate.py) uses only the ca779e92 method that checks the lift heights, leaving every other part of 596312f7 in place. In [these cuts](isolate.png) and [per-look records](isolate.csv) the first difference is this trial minus 596312f7. The second is ca779e92 minus the trial and thus includes the revised joint and step calculations. On the new ascending lists, 26 of 3,888 grouped levels moved over 3 dB between 596312f7 and ca779e92. Eight passed that threshold at the visibility change alone, and 18 others at the remaining changes. Two additional levels crossed 3 dB during the second comparison but stayed within 3 dB overall.

* On H, 684 triangles, 9.6 GHz, 340° / 8.5° VV, the visibility change alone gave −49.770 → −55.882 dBsm (−6.112 dB, 56.859 down). The remaining changes left that result in place.
* On G, 444 triangles, 1.526830451955822 GHz, 345° / 9.5° VV, visibility alone preserved −30.677 dBsm. The rest of ca779e92 gave −23.825 dBsm (+6.852 dB, 30.072 down).

These shifts across revisions have no known physically correct sign. For just the three ascending calls on the new geometries, adding the revised visibility loop to 596312f7 took 11.216 → 11.388 CPU seconds and 28.31 → 29.32 elapsed seconds with 125.0 → 128.3 MiB peak, including geometry setup. The [timing table](timing.csv) labels the revisions old, only, mid and new for 596312f7, this isolated loop, ca779e92 and 41aabfea respectively. The new process included more intervening calls, which can raise its high-water mark.

## Nanometer rounding

[Six-height numerical control](coalescing.csv) · [Ray intersections](grazing.csv) · [Azimuth plots](graze.png) · [Test code](graze.py)

The [height construction](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/small_roundings.py#L94-L110) rounds each height to the nearest nanometer, then groups identical values. It does not group every pair less than 1 nm apart. I injected six artificial rungs into the 84-triangle pilot, including heights straddling a rounding boundary and one rounding to zero. I fixed the net edge shares at 5 GHz and gave the rungs weights 1 through 6 divided by 21. The grouped result agreed with separately rounded and weighted fields within 8 × 10⁻¹⁵ dB on all 144 levels.

Rounding can change a near-tangent decision. I placed the top of the lower slot wall 0.1 nm below the nominal lifted path at x = 15 mm. Its upper wall starts at z = 4.3 mm. At 0° / 18°, rounding a 5.0000004 mm lift to 5 mm changed the leading-face clearance from −0.0313 to +0.1000 nm. Direct ray intersections with the original triangles confirmed that 22 of 22 edge pieces changed from hidden to clear. At 3.4 GHz HH, the unrounded return of −11.365 dBsm became −10.076 (+1.288 dB, 8.367 below the unrounded peak). Moving the lip 10 nm above or below the nominal path produced no difference. Across the three meshes two of 432 levels shifted, neither by 3 dB. Adding 7 GHz left all 432 unchanged. This is a deliberately constructed geometric boundary. I would keep the deterministic rounding.

## Separate defect in mixed coated lists

[Coated comparisons](metal.png) · [Fields and differences](metal.csv) · [Trial](mixed.py)

The submitted [coated-edge table](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/coated_skin.py#L185-L218) moves its grazing samples on a face when **any** frequency is metal there. Changing one row to zero ohms therefore changes the sampling locations for coated frequencies too. The external trial groups columns by which of the two faces are metal, makes the same original table per group and puts all columns back in place. A direct table test of all four metal states agreed with separate one-column tables to machine precision. The submitted mixed table differed by up to 0.00185 in absolute coefficient.

All tests use one bounce. The reference uses 100 + 80j ohms at every frequency. Set only the first row to zero. Compare all unchanged rows, mixed minus uniform. The first mesh is a box 190 × 140 × 60 mm at 0° elevation with 1, 1.018 and 10 GHz. The held-back meshes both use 84 triangles. One has a barrier at 19 mm, width 158 mm, full gap 1.84 mm and reversed diagonals at 0° elevation with 1.15, 3.4, 5 and 7 GHz. The other has a barrier at 28 mm, width 125 mm and full gap 2.4 mm at 9° elevation with 1.8, 4, 6 and 9 GHz.

The shifts were 288/288 on the box, 429/432 and 24/432 on the slots. Partitioning the table eliminated all 741/1,152 and preserved both the all-coated field and the zero-impedance row. No 3 dB gains or losses. The largest shift was on the first slot at 3.4 GHz, 345° / 0° VV, −56.448 → −56.403 dBsm (+0.04433 dB, 50.791 below peak). The trial gave −56.448 dBsm. This checks frequency independence only. Absolute coating accuracy remains unknown.

The [file-level check](saved.py) repeated the weak selected case and F with one bounce from ASCII STL through the public estimator to reopened GRIM files. It also repeated the first coated slot using an impedance CSV. The [saved fields](saved.npz) reproduced both zero bare-metal list changes and the +0.04433 dB coated shift, which disappeared under partitioning. The [seven calls](saved.csv) are separate from the timing comparisons.

## Cost and reproduction

The 46 list calls took 107.25 → 83.43 CPU seconds, 162.06 → 92.58 elapsed seconds and 174.5 → 172.2 MiB process peak from the stored 596312f7 runs to the 41aabfea repeat. Both the joint search and tube splitting changed between runs, so these totals cannot isolate the slot correction. The eight extra single-frequency controls used 7.28 CPU seconds. Six coated calls used 3.64 → 3.53 CPU seconds, 12.54 → 7.23 elapsed seconds and 108.5 → 107.2 MiB process peak for submitted versus partitioned. These small timing differences under variable load provide no reliable evidence of a speedup. Partitioning builds up to four tables and allocates a temporary group in addition to the final table. [Job costs](timing.csv) include matched ascending calls on the three new meshes. The other orders and individual frequencies are in [new_challenge.csv](new_challenge.csv). Costs exclude the extra isolated-height and precision controls. One worker per solve.

Run `bash PO_REVIEW_7/R1/run.sh` from the review checkout with Linux, Git, the project Python dependencies, NumPy, pandas and Matplotlib 3.7+. This imports each revision from a temporary archive. The script reuses archived Round 6 controls. It writes only this study's results in the checkout. Run `python -B PO_REVIEW_7/R1/check.py` for offline validation or `python -B PO_REVIEW_7/R1/score.py` to regenerate the tables and plots. All NPZ fields are complex amplitudes in meters, with azimuth before frequency when present and VV, HH last. Cross-revision comparisons assess numerical consistency. The physical error remains unknown.
