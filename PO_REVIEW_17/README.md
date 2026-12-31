# PO Solver cross review 17

**The independent integration test leaves the half-taper design ranking intact. The original taper exposes a separate frequency instability in the external coupled solver. Forcing its strongest symmetric current coefficient to zero makes both neighboring results worse.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Previous round](../PO_REVIEW_16) · [Offline checks](verify.py)

Codex built the coupled trials, direct integrators and whole-vehicle quadrilateral controls outside GRIM. The coupled solver eliminates the two round ends with two-way feedback to the triangular band. The tab's GHOST option replaces the bare body and retains the PO fin increment. The tab values used for comparison are from [Round 16 R4](../PO_REVIEW_16/R4). Nothing in the application changed. These are calculations on perfect conductors. Control ranges provide estimates of sensitivity without absolute error bounds.

## Results and commands

|Issue post|Report and data|Main finding|Repeat from the review checkout|
|---|---|---|---|
|[R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243029410)|[Higher integration](R1)|No additional 3 dB passes on either half-taper drawing. T12 and G12 both get all 296 eligible design signs right.| `bash PO_REVIEW_17/R1/run.sh` |
|[R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242815312)|[Local integrals](R2)|All 26,208 self and 336 junction blocks improve at higher order. No sign or sector mapping defect found.| `bash PO_REVIEW_17/R2/run.sh` |
|[R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243008089)|[Whole-vehicle references](R3)|The ordinary control moves at most 0.487 dB from the center at either offset. Its root change follows a different pattern.| `bash PO_REVIEW_17/R3/run.sh` |
|[R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243296704)|[Interior fields](R4)|The current seen at the roots is concentrated on the wall. Imposing one zero coefficient costs 40 net passes at the lower offset and eight at the upper one.| `bash PO_REVIEW_17/R4/run.sh` |
|[R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243056937)|[All self and edge replacements](R5)|No T12 or G12 pass gained. Four L12 gains repeat one look whose control spread is 4.916 dB.| `bash PO_REVIEW_17/R5/run.sh` |
|[R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243286998)|[Frequency and singular directions](R6)|One singular contribution accounts for the T8 complex field step to within 0.411% and 0.711% in relative norm without a fitted coefficient.| `bash PO_REVIEW_17/R6/run.sh` |
|[R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243112293)|[Root contacts alone](R7)|Direct replacement at the 168 root contacts moves no level by 0.010 dB or more.| `bash PO_REVIEW_17/R7/run.sh` |

Each case uses a 96 × 8 inch four-fin PEC ogive and 432 samples including 108 distinct combinations under quarter turns. Azimuth is 0°–355° by 5° from +x toward +y. Elevation from the waterline is −60°, 0° or +60°, with VV and HH. A miss is strictly over 3 dB in magnitude. Each report links to signed data and plots, including weak levels.

## Which conclusions travel?

### Half taper, aft radius 5R/6

At 10 GHz the T12 diagonal and G12 charge-slope trials miss 28 and 24 levels out of 864 against F871 after direct integration. Against the finer ordinary span grid the counts become eight and 16. The independent controls change the ranking of the two spaces. On the same 296 qualifying B minus A comparisons against either ordinary grid, T12 misses zero changes and G12 misses four. This is one design pair with 74 distinct qualifying look and polarization combinations. Agreement with the two ordinary grids does not extend to every fitted control. Keep the bases and references separate.

![B minus A with all direct self and edge integrations](R5/paired_T12.png)

### Original taper, aft radius 2R/3

T8 ties eight groups of span currents across the twelve fixed span cells. At 10 GHz the weakest singular direction in the invariant sector matches the earlier integration-sensitive root pattern to 0.99999965 normalized overlap. Its interior field violates the closed-conductor condition. The physical current density test places 98.13% of the squared band response on the wall. This concerns a numerical trial, and there is no evidence here for a new GRIM code defect.

|Frequency, GHz|T8 misses|T8 with one coefficient zero|T12 misses|L12 misses|G12 misses|
|---|---:|---:|---:|---:|---:|
|9.9999|136|176|28|16|132|
|10|284|156|192|24|36|
|10.0001|160|168|40|76|16|

All counts use 432 levels against ordinary Q246 at the same frequency. The upper point is a diagnostic just above the requested band. The L12 and G12 rankings reverse between offsets. Frequency spread had 176 false alarms on L12 and 200 on G12 when used to detect a bad center level. No universal accuracy rule follows.

![T8 levels and changes from the center](R6/T8_steps.png)

## Recommendations

1. Keep the direct integrals for verification. Stop treating the order of corners at the root as a remedy for the field error on these two drawings.
2. Retain 40°/−60° HH, 55°/−60° VV and 85°/+60° HH as frequency regression cases. Do not suppress a current solely because it is large at the center.
3. Test an interior-stable formulation of the coupled equations next. Keep the physical mesh and all three frequencies fixed for the first comparison. Reserve separate interior sites for evaluation and repeat on a new fin drawing. Require improvement in the exterior levels and held interior fields, with gains, losses, CPU seconds and peak memory reported separately. Keep the independent ordinary and interior-fitted whole-vehicle controls.

## Reproduction

Use branch `codex/po-review-17-29c28b3a`. Run `python -B PO_REVIEW_17/verify.py` to replay the archived comparisons, audit the shared fields and selections, and check the links, plots, archives and script syntax. This works in an export of the review directories without the GRIM application. The checks require Python, NumPy, SciPy, pandas, Matplotlib, Pillow and Bash.

Full generation writes data in the report directories. Use a disposable Git checkout with the earlier reviews, Git, patch and g++ supporting C++17 on Linux. The shared preparation scripts extract pinned kernels from earlier commits. R5 and R7 use R1 and R2. R6 uses R3. R4 rebuilds R6 and adds the interior tests, so a complete rebuild can run R1, R2, R3, R5, R7, then R4. Run serially when memory or disk space is tight. R3 used about 8.284 GB of matrix scratch. The reported peak resident memory includes mapped data. Times are from a shared host, using one thread per solve.
