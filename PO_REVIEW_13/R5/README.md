# R5 · Transfer to a second full-size fin design at 10 GHz

**On drawing B the GHOST option reduces 10 GHz misses from 126 to 108 on 396 totals passing the span test, yet both tab methods miss the size of the design change by over 3 dB on 116 of 188 qualifying oblique comparisons.**

[Complete vehicle](amp.png) · [Bare hull](bare.png) · [Fin increment](increment.png) · [Design change](change.png)

Run `bash PO_REVIEW_13/R5/run.sh` from this review checkout. The runner extracts [GRIM 153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) in temporary space. Use `python -B PO_REVIEW_13/R5/check.py` to verify the published fields without solving. Codex built the whole-surface and compact direct solvers outside GRIM. This checks the transfer of [Round 12](../../PO_REVIEW_12) numerical settings to the fin geometry of B at 10 GHz. The same drawing has already been studied at [3 and 5 GHz](../../PO_REVIEW_9/R4). Both designs use the same hull. There are no measurements and no bound on the physical error.

## Geometry and independent checks

Use the 96 × 8 inch PEC vehicle with a 10 inch aft taper and 24 inch tangent ogive. Four equal fins meet the taper over stations 50.8–203.2 mm and occupy 3.75° at each root. A has the first fin at 12°, 76.2 mm span and 5 mm tip thickness. B puts the first at 19°, increases span to 93.13 mm and uses a 4 mm tip with 5.29 mm tangential offset, spanning axial stations 12.7–114.3 mm. The other fins repeat every 90°.

The nose points along +z. Azimuth increases from +x toward +y in steps of 5° from 0° to 355°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. There are 432 samples. The whole-surface solver computes 108 and repeats by quarter turns. The tab computes all 432 independently. [R6](../R6) isolates a small asymmetry in the submitted tab's bounce subdivision on B. All figures and counts here use the unmodified tab. They preserve the different values at equivalent directions.

The [drawing wrapper](drawing.py) uses the [Round 9 swept quadrilaterals](../../PO_REVIEW_9/R1/mesh.py) with the [streamed electric field integral equation](../../PO_REVIEW_12/R1/stream.py). It checks tip corners and directions in the actual drawing frame, then rotates coordinates rigidly by −7° for the existing footprint and physical edge checks. All fields use B's original orientation. In a short control, a direct physical solve on 624 panels and 1,152 currents at 10 GHz agrees with the streamed solver to relative errors of 8.07 × 10⁻¹⁴ for the whole field, 3.62 × 10⁻¹⁴ for the bare field and 1.39 × 10⁻¹³ for the root vectors. This checks connectivity and algebra, with neither the full vehicle nor physical accuracy inferred from that coarse mesh.

F871 uses 871 meridian intervals × 96 angular cells, 32 cells along each chord, 16 along the span and one through the thickness. Its 87,840 physical panels carry 175,584 currents. S24 has the same wall and root cells, 24 span cells and 89,952 panels with 179,808 currents. Both share all 264 physical root edges with the wall. Nominal matrix orders are 2/4/6 for far, near and singular pairs. Excitation and reciprocal observation use order 4. Both controls have the same bare calculation by construction. The span test can miss a common error in that term, particularly the [known integration sensitivity](../../PO_REVIEW_12/R6). A small difference between these two controls establishes local span sensitivity only.

The [tab observer](observe.py) checks the automatic-bounce runs on 15,072 triangles. In complex units the tab option is PO on the entire vehicle minus PO on the extracted bare body plus GHOST on that bare body. The corresponding PO and option increments agree within 2 × 10⁻¹² m. The increment in each whole-vehicle reference is the complex complete return minus the bare field of the closed wall. This includes the current induced on the body by fitting the fins.

[Levels, differences and phase](levels.csv.gz) · [Counts](summary.csv) · [By region](regions.csv) · [Each cut](cuts.csv) · [Depth](depth.csv) · [Run costs](timing.csv)

## Level comparisons

Levels are 10 log₁₀(4π |F|²) dBsm for amplitude F in meters. Signed differences subtract F871. Depth is below F871’s peak for that field on the same elevation and polarization cut. A miss requires an absolute difference strictly greater than 3 dB before rounding. A switch means a method passes against one span grid and misses against the other. To pass the level screen, both controls must agree within 0.5 dB on the specific field. The joint screen requires the total, bare field and increment to pass separately. The additional complex test compares their complex changes with 1 − 10⁻⁰·⁰²⁵ or 5.59% of the corresponding F871 magnitude.

Against F871 on all 432 B samples the GHOST option gains 34 passes and loses 16, reducing misses from 150 to 132. At −60° VV it gains 20 and loses eight, and at +60° VV it gains six and loses zero. At −60° HH it changes no decisions. At +60° HH it gains and loses eight each. Both methods pass every broadside total. The shared increment misses on 84 of the 144 broadside samples and 196 of the 288 obliques. Even where all 144 totals pass, holding the fin term fixed can hide large differences from the whole-vehicle calculation.

|B depth below cut peak|Total samples|PO total misses|Option total misses|Increment samples|Shared increment misses|
|---|---:|---:|---:|---:|---:|
|0 to under 10 dB|328|90|68|216|124|
|10 to under 20 dB|96|52|56|176|120|
|20 to under 30 dB|8|8|8|36|32|
|30 to under 40 dB|0|0|0|4|4|

Depth is calculated separately for the two fields. The total gain comes from the strongest 10 dB of the cuts. In the next 10 dB the option loses more than it gains. The bare estimates differ from F871 by over 3 dB on 72 samples for the plain tab and none for the GHOST option. The tab option replaces just this bare contribution. Each bare cut contains only one distinct response to numerical precision in the reference.

[Span changes and root vectors](span.csv.gz) · [By field and region](span_summary.csv) · [Independent check on R6's PO trial](correction.csv)

Increasing the span resolution changes 36 oblique totals by over 0.5 dB, with maxima of 1.110 dB and 7.856°. The increment changes by over 0.5 dB on 84, with maxima of 2.674 dB and 14.055°. None of the 432 totals or increments moves by over 3 dB. The bare fields are bitwise identical on B. The two F871 bare hull calculations for A and B agree within 5.4 × 10⁻¹⁴ m. For B the median relative change of the root-current vector on oblique looks is 20.67%, up to 55.51%. The same 264 signed trace edges appear in the same physical order. The oblique RMS complex radiation changes attributed to the arms and remaining wall are 2.653 mm and 2.609 mm. Their sum changes by only 0.489 mm RMS. This partition uses the [R2 convention](../../PO_REVIEW_12/R2) for the wall halves of the root currents.

|B selection|Samples|PO misses|Option misses|Gain / loss vs F871|Gain / loss holding against both|
|---|---:|---:|---:|---:|---:|
|All|432|150|132|34 / 16|28 / 16|
|Total stable|396|126|108|34 / 16|28 / 16|
|All three levels stable|336|108|88|32 / 12|28 / 12|
|Levels and complex test|288|84|68|28 / 12|28 / 12|

On the 396 qualifying totals, two PO decisions and twelve option decisions switch when the numerical comparison point changes from F871 to S24. All 144 broadside samples stay inside the joint level screen. Four broadside B samples fail the stricter joint complex test on the increment.

|Azimuth / elevation, pol, field|F871 dBsm|Depth dB|S24 dBsm|Range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|---:|
|85° / −60° VV, total|−21.972|4.671|−22.077|0.105|−26.098 (−4.127)|−22.265 (−0.294)|
|10° / +60° HH, total|−38.608|13.832|−38.521|0.087|−39.005 (−0.398)|−45.326 (−6.719)|
|55° / −60° VV, total|−42.447|25.146|−42.978|0.532|−24.609 (+17.838)|−30.747 (+11.700)|
|35° / −60° VV, increment|−53.689|32.703|−51.015|2.674|−36.739 (+16.950)|−36.739 (+16.950)|

The first two rows show a gain and a loss that each hold against both span controls. The others show what falls outside the screen. The separate [R6 rotation correction](../R6) gains two provisional PO passes at 55° and 235°/+60° VV against F871. Those gains disappear against S24. At 55° the trial moves PO from −27.374 to −27.590 dBsm. F871 gives −30.501 dBsm, 6.574 dB down, for differences of +3.127 and +2.911 dB. S24 gives −30.984 dBsm, 7.105 dB down, for +3.609 and +3.394 dB. The 0.483 dB range passes the total screen. Correcting a numerical rotation inconsistency has no demonstrated 3 dB accuracy gain across these two grids.

## Candidate rankings

[Paired changes](changes.csv.gz) · [Counts by region](ranking.csv)

Here the design change is B minus A in dB at the same look and polarization. Require the span controls to agree within 0.5 dB on each vehicle and both matched design changes to have the same sign with magnitude over 0.5 dB. Count a tab prediction as correct when its sign agrees. The joint count additionally requires both vehicles to pass the joint level test. For the last two selections, require all twelve combinations of the [six earlier A controls](../../PO_REVIEW_12/R8) and two B controls to agree in sign and exceed the same 0.5 dB floor. Apply the joint level test on every control for each drawing, then add the complex test. These secondary selections widen the known A sensitivities only. No equally broad sensitivity study is available on B.

|Eligible changes|Samples|PO sign right|Option sign right|PO size misses over 3 dB|Option size misses over 3 dB|
|---|---:|---:|---:|---:|---:|
|Broadside, matched span grids|72|68|64|0|0|
|Oblique, matched span grids|188|124|128|116|116|
|Oblique, joint levels|116|88|92|72|68|
|Oblique, all earlier A controls and joint levels|12|12|12|4|4|
|Oblique, also complex test|12|12|12|4|4|

At 35°/+60° VV, F871 moves from −39.097 dBsm on A to −25.414 on B, a +13.683 dB change. The new B level is 1.486 dB down. The two matched changes span only 0.239 dB. PO predicts −0.101 dB and the option −0.321 dB. This direction fails the wider test on A.

The twelve oblique samples passing the wider test represent just three distinct directions, all −60° HH. At 75° on this cut, F871 changes from −22.973 to −20.854 dBsm, 3.946 dB below B’s peak. All twelve choices of numerical reference give increases of 1.873–2.262 dB. The tab predicts +8.824 dB and the option +8.083 dB. Both get the direction right and miss the size by 6.706 and 5.964 dB against F871. That one direction accounts for all four misses in the last row.

## Resources

PO took 5.86 CPU seconds and 204 MiB in a fresh process. The option took 105.54 CPU seconds and 1,550 MiB, adding 99.68 CPU seconds and 1,346 MiB. Both used one worker and the same 10 GHz mesh and cuts. The external F871 solve took 204.42 CPU seconds, 302.51 elapsed, 1,267 MiB peak process memory and 8.28 GB of temporary disk. S24 took 292.52 CPU seconds, 437.45 elapsed, 1,899 MiB and 11.11 GB of temporary disk, adding 88.10 CPU seconds, 632 MiB and 2.82 GB over F871. Filesystem cache is additional. Times come from single runs under shared load.

The overall pass gain on this fin set gives no general rule for ranking two designs. The matched span test changes only one numerical choice. The earlier wider test on A shows how few oblique directions survive other choices. A physical accuracy claim would require a better resolved reference on both drawings.
