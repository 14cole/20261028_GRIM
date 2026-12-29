# T2, blind comparison

Run from the prescribed review directory with `OPENBLAS_NUM_THREADS=1`. Runners print the loaded solver path and require it under src.

```
refenv/bin/python ref/t2.py
refenv/bin/python ref/t2_grid.py
refenv/bin/python ref/t2_per.py
refenv/bin/python ref/t2_inv.py
refenv/bin/python ref/t2_loss.py
refenv/bin/python ref/t2_last.py
refenv/bin/python ref/t2_grid_check.py
venv/bin/python proto/t2_run.py
venv/bin/python proto/t2_run.py grid
venv/bin/python proto/t2_winner.py
venv/bin/python proto/t2_witness.py
venv/bin/python proto/t2_fault.py
refenv/bin/python proto/t2_cert.py
```

For a single case, append its ID to `proto/t2_run.py`. Keep the supplied cases for reproductions, since different optimizer versions may produce different witnesses. References use SI c while FREDDY's computed c differs by about 3.5 parts in 10¹¹. The witness runner rescales d by that ratio to hold the phase fixed in the extremely narrow short circuits.

## Methods

All results are maxima in dB at normal incidence, front sheet where specified, PEC backing, TE, discrete frequency targets. Each row is one stack, even S4 with six frequencies. Verify uses seed 893721, default 64 samples and two refinements. The reference column gives a certified lower bound or a multistart estimate. See the matching JSON case files for exact inputs and brackets. These deliberately selected stress cases do not estimate production error rates.

- S0–S5. Interval upper bounds within 0.0021 dB of feasible witnesses. For a single layer with equal loss tangents, write u = thickness scale × √(ε scale × μ scale), y = √(μ scale / ε scale). Subdivide u. At fixed u the rational expression for reflected power increases with a convex function of log y. Use the two extremes from interval contractions. See `ref/t2.py:certify`. An independent travelling-wave recursion checks the standing-field recurrence at nominal conditions.
- M0–M7. Alternating lossless quarter-wave transformers. The imaginary input voltage with PEC termination reverses sign inside each interval in the JSON. The real transfer matrix acting on (imaginary voltage, real current) has determinant one, so current cannot also vanish. A parallel sheet cannot absorb power at that zero. Continuity and passivity then give exactly 0 dB. Frequencies, material constants and thicknesses vary across the corpus as given in the cases.
- Finite. Same as M1 with both loss tangents 0.00001. Interval propagation through all layers over the one active tolerance yields a maximum within [−4.011070, −3.991068] dB in 85 boxes. The direct witness is −4.011069 dB.
- L0–L4. Nine differential evolution runs per stack, seeds 71249 through 71257. L0/L1 use the independent real and imaginary axes in `t2_per.json`, superseding the original common-complex trial in `t2.json`. L2/L3 are lossless. L4 has only last-layer thickness uncertain and an additional interval proof. Agreement with differential evolution alone does not prove optimality.
- Peak search is the shared `highest(Scattering(...))` call. Verify runs the full candidate verification. Impedance includes the additional scalar extrema checks. Inverse per-layer results come from separate one-design grids. A pass means no higher than −10 dB. Blank entries were not run.

|Case|Reference|Peak search|Impedance|Inverse per-layer gap + target|Verify|Stable samples|
|---|---:|---:|---:|---:|---:|---|
|S0|-5.450193|-5.450193|-5.450193||-5.450193|True|
|S1|-4.351619|-4.351744|-4.351744||-4.351632|True|
|S2|-0.603630|-0.603632|-0.603632||-0.603630|True|
|S3|-0.166839|-0.166855|-0.166855||-0.174824|True|
|S4|-0.226442|-0.226442|-0.226442||-0.226442|True|
|S5|-1.106983|-1.107038|-1.107038||-1.106987|True|
|M0|0.000000|-0.000269|0.000000||-0.000044|True|
|M1|0.000000|-18.824488|-18.824488||-16.588967|False|
|M2|0.000000|-17.986431|-0.100889||-17.986431|True|
|M3|0.000000|-9.375152|-1.228031||-9.375152|True|
|M4|0.000000|-11.294564|-1.242605||-11.294564|True|
|M5|0.000000|-12.369224|-0.025904||-12.369224|True|
|M6|0.000000|-15.355774|-0.194486||-15.355774|True|
|M7|0.000000|-10.952278|-10.952278||-10.952278|True|
|Finite|-4.011069|-18.824786|-18.824786||-16.815903|False|
|L0|-1.221563|||-1.221563|-1.221563|True|
|L1|-11.726849|||-11.726849|-11.726849|True|
|L2|-0.000000|||-0.000000|-0.000000|True|
|L3|-0.000000|||-0.000000|-0.000000|True|
|L4|0.000000|||-32.986837|-36.500658|False|

## Where the answer changes

All false passes at −10 dB are listed below. Errors count once per stack and path. The paths overlap.

|Path|Miss >0.1 dB|Largest miss (dB)|False passes|
|---|---:|---:|---|
|Shared peak search|8/15|18.82449|M1 M2 M4 M5 M6 M7 Finite|
|Impedance|7/15|18.82449|M1 M7 Finite|
|Verify shared|8/15|17.98643|M1 M2 M4 M5 M6 M7 Finite|
|Inverse per-layer|1/5|32.98684|L4|
|Verify per-layer|1/5|36.50066|L4|

The returned peak is an attainable point. It can be far below the highest attainable reflection even when the samples at all refinements agree. For L4 the three verification levels give −45.43861, −45.43861 and −36.50066 dB. FREDDY itself returns −4.63 × 10⁻⁹ dB or closer to zero with only the last thickness scaled by 0.97193. In the Finite case it returns −4.011069 dB at shared thickness factor 0.9733500000341. In M0–M7 the adjusted direct witnesses are all within 1.1 × 10⁻¹² dB of 0.

## Inverse Design

For each n below, FREDDY evaluated all nine combinations. The incident sheet varies over 335, 375, 415 Ω/sq. The last thickness factors are 0.5, 0.75, 1. Every nominally full-thickness design has an exact interior short. An interval recheck using the grid's decimal rounding excludes shorts and certifies less than −16 dB over the full tolerance for all 18 alternatives. With lossless positive nondispersive layers the common thickness sweep is a frequency sweep. The imaginary input admittance is increasing between its poles (Foster's theorem), so either endpoint maximizes its absolute value on a pole-free interval. A shunt sheet adds real conductance and the reflected power increases with the squared susceptance. This checks the dense sweep maxima for the alternatives.

|Pairs n|Full-thickness reported peaks in Ω/sq order (dB)|True peak (dB)|Selected Ω/sq and last thickness factor|
|---|---|---:|---|
|3|−3.63165, −3.37145, −3.13384|0|375, 0.5|
|5|−18.69716, −19.45735, −18.29824|0|375, 1|
|7|−18.69617, −19.45602, −18.29713|0|375, 1|

Nine of 27 miss by over 0.1 dB. Six false passes, all three full-thickness designs at n=5 and n=7. The biggest miss is 19.45735 dB. For n=5 the fully searched grid returned the 375 Ω/sq full-thickness design at −19.45735 dB ahead of the half-thickness candidate at −19.45578 dB. A separate Keep 1 restart reproduced this, and Verify gave −19.45735 dB at all three levels with sampled_stable true. Rechecking exactly the chosen thickness at scale 0.971930000034 gives effectively 0 dB. The half-thickness design is certified below −16.9259 dB. Such reversals do not require hitting the 200-design cap. To materialize nine distinct grid points the runner raises the inclusive upper input by 10⁻¹² in after rounding the minimum and step to 14 places. Otherwise that last step would be above the entered maximum.

## Negative control and possible improvement

The planted fault removed μ scaling in a separate copy of the shared search. It changed S0 and S3 by more than 0.1 dB. S1 has zero μ tolerance. S2, S4 and S5 stayed within threshold.

`proto/t2_cert.py` is a sufficient test for exact shorts. It checks voltage signs on a feasible diagonal with directed interval arithmetic. A sign change proves a maximum of 0 dB regardless of its width. No crossing gives no verdict. Apply only to the implemented topology. The more general lossless-stack formula fails with internal sheets, losses, oblique incidence or frequency-dependent properties if one substitutes frequency variation for thickness scaling. The single-layer interval search in `ref/t2.py` and the finite-loss example in `ref/t2_loss.py` illustrate useful restricted alternatives. A production version needs validated arithmetic, limits on subdivisions, and explicit unresolved intervals whenever the budget runs out.
