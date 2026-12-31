# R4 · Fit the interior field on the original taper

**On drawing A the weight-one fit clears all 260 T12 and 184 G12 misses across the three frequencies against ordinary Q246, but both still miss the same 12 samples against fitted Q246.**

[Full numerical tables and plot index](results.md) · [Coupled equations](method.md) · [Pre-solve plan](../protocol.md) · [Every level](levels.csv.gz) · [Misses by depth](depth.csv) · [Timing](timing.csv)

Run `bash PO_REVIEW_18/R4/run.sh` from a disposable checkout. Use `python -B PO_REVIEW_18/R4/check.py` for the saved solutions and tables. Codex built both the two-way coupled solver and the separate independent quadrilateral controls outside GRIM. The comparison measures disagreement with those calculations. Absolute physical error remains unknown.

## Which calculation changed?

Use drawing A, the 96 × 8 inch PEC ogive with full aft taper, four 76.2 mm span swept fins, 5 mm thick at the tips. The 13,104 triangles in the band include the complete fins and 168 shared root fluxes. The two round ends use 733 meridian intervals and orders −40 through +40. Take all azimuths 0° through 355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Each frequency gives 432 samples, 108 distinct by symmetry. The upper frequency is a diagnostic 100 kHz above the requested band.

Hold both end equations fixed. Let the band equations give a little so that the total field better approaches zero at 192 sites inside the conducting body. W1 uses weight one throughout. No reference field is used in the fit. Test on 124 separate body and 24 fin locations. T12 retains the original diagonal basis, G12 allows two charge slopes, L12 allows a local loop, and T8 and T8c group span cells in different orders on the same triangles. Retain all five results.

Compare each level against [the ordinary Q246 reference](../../PO_REVIEW_17/R3), 87,840 quadrilaterals, and separately against its weight-one fit. At 10 GHz also compare the same two prescriptions with 89,952 quadrilaterals. Depth is from the ordinary reference peak on that elevation and polarization cut. Each signed error is trial minus control. A miss means magnitude strictly above 3 dB.

## Passes gained and lost

Each frequency column shows misses before → after W1 against the ordinary control. The last three columns pool 1,296 samples. A gain is a miss turned into a pass. Losses go the other way.

|Space|9.9999 GHz|10 GHz|10.0001 GHz|Gains / losses|Fitted control gains / losses|W1 misses vs fitted|
|---|---:|---:|---:|---:|---:|---:|
|T8|136 → 112|284 → 116|160 → 120|272 / 40|284 / 28|324|
|T8c|180 → 148|200 → 148|172 → 148|196 / 88|192 / 92|444|
|T12|28 → 0|192 → 0|40 → 0|260 / 0|248 / 8|12|
|L12|16 → 16|24 → 12|76 → 12|92 / 16|84 / 8|24|
|G12|132 → 0|36 → 0|16 → 0|184 / 0|184 / 12|12|

The largest ordinary-control errors after fitting are 2.739 dB for T12 and 2.618 dB for G12. The two methods clear 160 and 100 misses respectively within 10 dB of peak, plus 100 and 84 at 10–20 dB. No A reference sample lies deeper. Both pass against both controls on all 1,092 samples with a five-prescription range at most 0.5 dB.

Both held RMS measures improve on every sample for all five spaces. Exterior errors still get larger on 352 T12 and 404 G12 samples. Even within ±3 dB, a smaller interior field need not give the closer level. T8 loses 20 passes on the low side, where its median absolute error increases from 1.277 to 1.392 dB. L12 has four more VV misses in the 10–20 dB depth bin across the three frequencies.

![T12 levels and differences by azimuth, elevation and polarization](center_T12.png)

## Return to the three regression directions

Values at 10 GHz are in dBsm. Parentheses give the signed error in dB. Depth and the five-prescription reference range are in dB.

|Azimuth / elevation and polarization|Ordinary Q246|Depth|Range|T12 plain|T12 W1|G12 plain|G12 W1|
|---|---:|---:|---:|---:|---:|---:|---:|
|40°/−60° HH|−22.817|1.461|0.248|−3.971 (+18.846)|−22.927 (−0.109)|−21.974 (+0.844)|−22.705 (+0.112)|
|55°/−60° VV|−20.713|1.376|0.111|−18.985 (+1.728)|−20.897 (−0.184)|−20.809 (−0.096)|−20.794 (−0.081)|
|85°/+60° HH|−30.895|7.912|0.443|−17.360 (+13.535)|−31.582 (−0.687)|−33.341 (−2.446)|−31.881 (−0.986)|

At 9.9999 GHz G12 fails on the first direction. Ordinary G12 returns −11.695 dBsm against −22.843 (+11.148 dB, 1.543 dB down, five-prescription range 0.272 dB). W1 gives −22.711 dBsm (+0.132 dB). At the center even the coarser T8 improves at 55°/−60° VV, from −5.424 to −22.865 dBsm (+15.289 to −2.153 dB).

![Lower-frequency G12 comparison](low_G12.png)

### Why four more comparisons fail with a different reference

At 15°/+60° HH and the three rotations, the 10 GHz reference gives −41.235 dBsm, 18.251 dB down. T12 and G12 give −43.472 and −43.770 dBsm after fitting (−2.237 and −2.535 dB). Against the fitted value of −39.477 dBsm the errors are −3.995 and −4.292 dB. Refining the span gives −41.116 ordinary and −39.899 fitted. The four-control range is 1.757 dB. The disagreement persists on both grids. Treat this direction as unresolved.

[Refinement counts](refinement.csv) · [Four comparisons on every look](center_refinement.csv.gz) · [Samples within 0.5 dB across five prescriptions](stable.csv)

## Interior checks and cost

At the center the T12 component RMS on held body and fin sites drops from 2.401 and 1.797 to 0.00740 and 0.03539. G12 drops from 0.39261 and 0.18775 to 0.00787 and 0.04648. These use all four rotation sectors. For T12 the invariant sector accounts for 99.7% of the signed projection onto the complex change in the return at 10 GHz, falling to 76.7% at 9.9999 GHz. On T8 the corresponding change is 99.6% to 24.7%. Suppressing just the invariant sector would miss important parts of the change. [Decomposition](sectors.csv)

![Held interior fields with the fit](center_W1_inside.png)

The ordinary A fields, root vectors and invariant interior fields replay the earlier calculations. In two full-size sector checks at the center, direct tall QR and the reduced fit agree to within 6.83 × 10⁻¹² in relative current norm and 4.92 × 10⁻¹⁴ in the outgoing sector contribution. The minimum distance from a fin site to the band triangles exceeds 2.52 mm. The checks support the algebra. They cannot establish the physical accuracy of the fitted fields.

At 10 GHz forming and propagating the interior observations took 44.2 CPU seconds inside a shared 1,066.2-second build. After an ordinary solve add 5.15 seconds for T12 or 7.40 for G12 including the shared weight filters. The stored observation maps, drives and incident vectors add 80.2 MiB. Process peaks were 4,534 MiB for assembly and 1,439 MiB for the sweep including both direct QR checks. These peaks include mapped arrays. A separate plain assembly was not timed here.

Keep the fitted T12 and G12 calculations separate. The center-only result survives this frequency check on A. The next test changes span, tip chord, tip offset and thickness together on drawing C with the same sites, scale rule and weight. This is a formulation experiment. It identifies no GRIM defect.
