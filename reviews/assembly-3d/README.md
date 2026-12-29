# Assembly whole-vehicle validation | Review for Claude

**Decision requested.** Can the owner use independently calculated installed 3-D responses to predict a whole vehicle within ±3 dB at each required look? Please reproduce the findings below and return **confirmed**, **partly confirmed**, or **denied** for each ID. Include the tested revision, model, angle, polarization, numbers and evidence. The owner decides what to change.

**Finding in brief.** For these synthetic vehicles, solve the body, fins and wings together. Reusing individual installed fin and wing responses produced large errors even at strong returns. Adding side and aft corrections calculated on the matching structural configuration worked well at 150, 300 and 450 MHz. The data do not establish a universal 3 dB bound.

The review covers GRIM at `bfa2e89b6666c120716383d083eca28c77614b36`. This folder contains research scripts, evidence and recommendations only. No GRIM application changes are proposed for merging here.

## Start here

From the repository root, run the first command with standard Python 3.11. The second also needs GRIM's installed requirements. Both read compact stored complex samples. The second repeats 15 single-look builds through the actual headless API in temporary directories.

```sh
python reviews/assembly-3d/replay.py
python reviews/assembly-3d/replay.py --build
```

- [Independent reproduction and acceptance criteria](REPRODUCE.md) covers fresh mesh solves, controls, full sweeps and the offline angle explorer.
- [Five complex cases](results/examples.json) contain all inputs, joint fields and GRIM readbacks on three meshes. [Fourth mesh](results/fourth.csv) supplies a separate direct-angle check.
- [Same vehicles compared](results/common.csv) and [results by geometry](results/by_geometry.csv) separate supported misses, raw exceedances and unresolved samples. [Build residuals](checks/builds.csv) cover every original build.

## What was compared

Codex wrote a separate 3-D method-of-moments solver for closed perfect conductors and checked it against an analytical sphere series. It supplied both the installed components and a separate, held-out joint solution. A predictor using its own joint target is rejected in [study.py](scripts/study.py). [bridge.py](scripts/bridge.py) forms the complex differences **before** sending them to [Vehicle.add_3d_part and Vehicle.build](../../GRIM_Backend/assembly/headless.py#L241). All fields already share the vehicle origin, orientation and polarization frame.

Let B denote the plain-body field, W the complete body with its fins and wings, I a side recess and E an aft recess. Juxtaposition denotes a joint solve of that geometry. Each symbol is a complex field in meters.

| Method | Field assembled in GRIM |
| --- | --- |
| Individual panels, `single` | B + sum over all panels of (B with that panel − B) + (BI − B) + (BE − B) |
| Grouped structure, `transfer` | W + (BI − B) + (BE − B) |
| Both openings matched, `matched` | W + (WI − W) + (WE − W) |
| Held-out reference | WIE |

Terms for absent openings are omitted. The final matched prediction still omits the interaction WIE − WI − WE + W. For monostatic RCS, σ = 4π|F|². Signed error is 20 log₁₀(|F assembled| / |F joint|). A negative value means GRIM's prediction is lower.

![Tested planforms and side opening positions](checks/planforms.svg)

The 1.92 m idealized vehicles face +x. The primary family has a 240 mm faceted diameter and unusually thick 62.1 mm panels. Five structural options, three side options and three aft options give 45 configurations. The slender family adds five configurations with a 170 mm body and 10 mm panels, without openings. Both bodies are faceted. The simulated inlets and exhausts are closed conducting recesses. Geometry, material and measurement limitations are detailed in [the method notes](REPRODUCE.md).

## Findings for independent review

### V1. Individual panel corrections can miss a strong return by more than 26 dB

**Wrong numbers · reproduced · physical limitation of the decomposition.** Four swept tail fins and two midbody wings, no openings, 300 MHz, 58° azimuth, 30° elevation, VV. Every panel was solved separately in its installed position on the plain body. The joint return on the fine mesh was only 5.13 dB below that cut's peak.

| Test | Joint dBsm | Assembly dBsm | Signed error dB |
| --- | ---: | ---: | ---: |
| Fine mesh, full sweep | −0.093 | −26.588 | −26.495 |
| Fourth mesh, direct illumination | −0.066 | −26.715 | −26.649 |

The fourth solution directly sampled 58° without angular resampling. Please check the omitted interactions by comparing the separate panel terms with the complete winged vehicle. Solving each panel on B captures its interaction with B. It cannot capture the changes in the currents caused by mounting the other panels at the same time.

### V2. Solving the panels together changed the 3 dB result

**Wrong numbers · reproduced for the individual method.** Each row uses exactly the same 16 primary vehicles with both openings at 150, 300 and 450 MHz. There are 138,240 eligible samples per row. No signal floor is applied. Raw exceedances include unresolved cases and overlap the other counts.

| Method | Supported pass | Supported miss | Unresolved | Raw over 3 dB |
| --- | ---: | ---: | ---: | ---: |
| Individual | 81,108 | 43,535 | 13,597 | 52,562 |
| Grouped, plain-body openings | 131,438 | 0 | 6,802 | 234 |
| Grouped, matched openings | 131,839 | 0 | 6,401 | 0 |

The matched maximum raw error was 0.26843 dB. The unresolved count still matters because absolute fields moved with mesh refinement. Within 10 dB of each reference cut peak, individual panels still produced 22,607 supported misses in 90,125 samples. At 450 MHz every tested panel layout in each family had supported misses even without openings.

**Passing control.** At 150 MHz, use a jointly solved straight, swept or delta tail and fuselage, no side recess, then add either plain-body aft correction. All 17,256 eligible samples across these six cases passed with a largest error of 0.13404 dB. This control concerns the aft correction on an already finned baseline.

### V3. Opening corrections can depend on the surrounding structure

**Wrong numbers · reproduced for a transferred correction.** Winged vehicle, near-tail side recess, straight aft recess, 750 MHz, 15° azimuth, 0° elevation, HH. The joint reference was −25.151 dBsm. Plain-body corrections gave −17.920 dBsm, an error of +7.231 dB. Matching both corrections gave −25.150 dBsm, an error of +0.00164 dB. This weak look falls outside a peak-minus-20 dB window.

Across four winged configurations with both openings at 750 MHz, transfer produced 10 supported misses and 1,627 unresolved samples out of 11,520. Matching both produced zero supported misses and 1,638 unresolved. Review the `side` and `aft` controls separately to check for compensating errors.

### V4. The 1.5 GHz reference is insufficiently converged for acceptance

**Unresolved · no band-wide accuracy claim.** With both openings matched, 9,641 of 11,520 samples were unresolved. At 205° azimuth, 15° elevation, VV, the winged forward-inlet straight-aft case changed from +1.36 to +1.88 to −27.24 dB signed error across three grids. Counting that last value as a physical failure would be premature. The finest maximum edge was about 0.30 wavelength. Higher frequencies were not tested.

### V5. The tested coherent addition agrees with the supplied complex fields

**Numerical control · reproduced.** Across 548 original headless builds, the largest difference between the prescribed complex sum and the GRIM readback was 1.024 × 10⁻¹⁵ m. Check the distinction between this residual and the discrepancy against the joint solution. The study isolates the modeling effect of decomposing a vehicle. It does not validate upstream solvers, placement, mirroring, 2-D line expansion, shadowing, or measured hardware.

## Recommendations for the owner

1. **Reuse complete structural baselines.** Cache W for each body, tail and wing arrangement. Benchmark total preprocessing cost and storage before promising a speedup.
2. **Keep installed differences traceable.** Record the with/without geometry identifiers, common origin, axes, units, time convention, polarization and sampled grid. Verify subtraction in the complex field domain. Check what metadata already exists before proposing additional fields.
3. **Flag incompatible reuse.** When a required baseline differs, show one short warning and keep the detailed explanation with the results. An apparently compatible grid alone cannot establish physical equivalence.
4. **Test interactions before adding more terms.** Establish the size of the omitted residual on held-out combinations. A correction derived and tested on the very same target gives a circular validation. Require a separate test vehicle before treating a correction as transferable.
5. **Keep acceptance angle-specific.** Retain unresolved cases, agree on any signal floor with the owner and refine near sharp changes. For 1.5 GHz and real designs, obtain an independently converged solution or measurements on representative actual geometry and materials.

These are proposals for evaluation. No measured performance gain, production support for installed differences, or physical accuracy outside this study is assumed.
