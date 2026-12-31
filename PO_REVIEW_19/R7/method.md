# Method for the third D7 grid

[Generator](fine19.py) · [Physical checks](audit7.py) · [Level and flag checks](compare7.py) · [Figure script](figures7.py) · [Summary](summary7.py)

The 20 ordinary grid discrepancies above 3 dB in [R2](../R2) prompted this additional calculation on D at 7 GHz. The new result tests the stability of that comparison. It uses the same perfect electric conductor assumptions and cannot supply measured uncertainty. Codex built both the whole-vehicle control and the coupled trial outside GRIM.

## Reference

The [R2 method](../R2/method.md) defines the exact drawing, quadrature, interior fit, signed fluxes, field convention and geometry checks. Keep the 66 × 8 inch hull, 10 inch aft taper, 16 inch ogive and 12° root azimuth. The four fins have 80.433 mm span and 4.8 mm thickness at the tip. Grid c changes meridian resolution, fin chord and span together. Every grid retains 96 circumferential cells, all angular orders, one thickness cell and the same integration rules.

|Grid|Meridian|Chord × span × thickness|Panels|Fluxes|Root edges|
|---|---:|---:|---:|---:|---:|
|[a](../R2/D7a.npz)|305|20 × 8 × 1|30,624|61,152|168|
|[b](../R2/D7b.npz)|425|24 × 16 × 1|44,000|87,904|200|
|[c](D7c.npz)|554|32 × 24 × 1|59,520|118,944|264|

The new grid uses the [disk-backed equations](../../PO_REVIEW_15/R2/connected.py). After each two-sided elimination the original cross block stores the data needed for back substitution. The nominal scratch size is 16 × (49 × 1,107² + 96 × 1,107 × 3,265) = 6,512,401,296 bytes. R2 kept those matrices in memory and used the same algebra. The timing table gives process peak RSS and matrix storage separately. It excludes compilation, serialization and figures. Its fit-stage time starts after building the reciprocal response products.

Rebuild every physical mesh and compare its coordinates to the independently dimensioned hull and fins. Check that noncollapsed edges have exactly two incident faces and opposite signs. Match observation sites on all grids, check inside by ray parity, and bound clearance allowing for panel warp. All three meshes sample the same 192 interior training points and withhold 124 other body points and 24 fin points. [Topology](geometry.csv) · [Sites](sites.csv)

Recompute held RMS from stored complex fields and check the three full-site scaled least squares objectives, the zero wall-flux constraints, integral and dyadic probe expressions, compressed cross-block verification, back substitution and root fluxes. The comparison groups signed fluxes into the same 40 bins as R2. For bare and incremental rows, interior and junction columns refer to the ordinary connected solution. [Checks and resource use](timing.csv)

## Comparisons

Take monostatic VV and HH at 0° through 355° by 5° azimuth, from +x toward +y, at elevations −60°, 0° and +60° from the waterline. This gives 432 samples or 108 distinct combinations with fourfold symmetry. Convert complex E in meters to 10 log₁₀(4π |E|²) dBsm. Depth uses the peak of the same elevation and polarization. Each depth bin includes its lower endpoint. Include all weak samples.

* [Grid steps](levels.csv.gz) use second minus first. Thus bc is c minus b. Depth uses the first level. A 3 dB miss exceeds 3 dB in magnitude. Gains and losses change whether the step fits inside 3 dB compared with the ordinary total on the same grid pair. Recoveries and new misses compare each method's c − b step against its own b − a step. The increment subtracts the bare complex field from the ordinary connected field before conversion to dBsm.
* [Ranges](ranges.csv.gz) use ordinary and W1 levels on a and b, b and c, or all three. Those are four, four and six controls. The wide ranges include the three additional fitted prescriptions from R2 on each grid. Depth here uses ordinary c. A close subset keeps samples with range at most 0.5 dB. Check the a and b range and each a to b step directly against R2.
* [Flags](flags.csv) compare the original b − a step or a and b four-control range to a cutoff before considering c. The outcome tests the magnitude of c − b at the indicated threshold. A false alarm means a flag with no threshold crossing in c − b. A missed crossing has no flag. These tests share grid b, and the third solve was requested after reviewing the b − a results. They diagnose numerical sensitivity on one drawing.

## Frozen trial

Read only the saved [D7 trial](../R4/D7.npz), with the [R4 method](../R4/method.md). The triangle discretization uses 13,104 triangles and 19,752 fluxes, with the unchanged T12 and G12 spaces. Each supplies ordinary, W1 and weight ten (strong) fields. Check the signed angular orders, assembly diagnostics and reconstruction of every outgoing amplitude from its component fields. No fitting, parameter change or trial solve occurs in this section.

The [trial comparisons](trials.csv.gz) store those same six predictions twice, once against b and once against c. Signed errors subtract the selected reference. The primary reference is ordinary on that grid and the fit comparison uses W1 on that grid. In rows for c, recovered means a miss against b becomes a pass against c. A new miss is the reverse. Rows for b reverse this direction. Gains and losses compare the trial fit to the ordinary trial within a space at fixed grid and reference. For both tolerances the separately stored W1 depth bins use W1 peaks. The all-pass, all-miss and split columns test 3 dB against all six ordinary and W1 references across a, b and c. The three close subsets are saved separately.

[Prior close](trials_ab_close.csv) · [Last two grids close](trials_bc_close.csv) · [All six close](trials_abc_close.csv)
