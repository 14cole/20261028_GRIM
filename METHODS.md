# Interpreting the stress tests

[Parameters and geometry](scripts/cases.py) · [Run and residual collection](scripts/run.py) · [Acceptance arithmetic](scripts/gates.py) · [Physical reference](scripts/modal.py) · [Row exchange](scripts/repair.py) · [Coverage certificate](scripts/bound.py)

## Geometry and methods

These are prescribed P1 polygons with clockwise boundaries. Dimensions are metres. The case name encodes family, MHz and shell or first-body panels. The petal cases place a nonuniform lobed core off center in a lobed outer loop. Relative permittivities are 3.4 − 0.08i and 400. Other variants change core contrast, electric loss and magnetic response. The gap control has two unequal ellipses, with a nominal continuous separation of 60 µm. The remapped polygon vertices can make the actual separation wider. The two-core controls use distinct material identifiers and a second magnetodielectric loop. The 16- and 32-panel small loops deliberately stress sample coverage. These are numerical stress fixtures, without independent proof of mesh convergence for arbitrary shapes.

All survey solves use the research 'C' operator, with paired target queries, weighted sampling, squared row weights, first-power column weights, experimental direct flux on eligible complete P1 loops, support-aware angular QR and retained correction. The dense reference is direct LU on the identical mesh without the compressed hooks. No comparison with the shipped standard fit is implied. The original allowance is the internal absolute list-fit allowance after applying the calibration scale. Changing its multiplier does not change a solve threshold.

| Label | Calibration rows | List allowance |
|---|---|---|
| old | Original centers and fill | Original |
| guard | Shift alternate centers one index earlier within the leaf only when more distinct groups are represented | Original |
| quarter | Original centers and fill | One quarter |
| new | Guard then fill | One quarter |
| move | New plus a targeted exchange after fill | One quarter |
| pad | New with minimum 65 rows only on the pocket case | One quarter |
| extra | Pad plus targeted exchange | One quarter |
| eighth | Guard then fill | One eighth |

The guard compares midpoint coverage before the random fill. It counts distinct blocks without requiring a superset. The observed tests never lost a block in the layout sweep, which does not prove they cannot lose one. These are calibration samples. A separate validation draw and full dense audit answer different questions. The independent fit and validation stream labels are in each spec. The second label seeds the generator of the actual validation seeds, recorded in the raw JSON.

## What the checks say

- Report the solver gate from both solves, condition estimates at most 10⁶, both full-row errors at most 10⁻¹² for every column, and measured calibration and sample checks at most 10⁻¹¹. Require complex field error at most 10⁻¹⁰ of the corresponding reference channel peak. strict_ok requires all these checks. The proposed 0.00001 dB and 0.00001° tests are offline diagnostics, never a substitute for any failed check.
- The all-row audit is against the actual dense matrix A. The residual b − Ax is split into b − Hx and (H − A)x. In details.csv, full_e, ret_e and op_e give their respective maximum equilibrated errors. Maxima may occur in different columns. Do not add them as estimates of a measured field error.
- At 0.85 GHz on 800 panels per loop, the original VV residual is dominated by operator error. The worst equilibrated VV error was 5.87 × 10⁻¹³, with the operator term about the same, even as the field missed the comparison. The two guard-only and original field digests match. The quarter-only and combined digests match. The random fill already covered all four blocks. Tightening the allowance fixed that case. Moving the midpoint alone left the misses unchanged.
- At 2,144 panels per loop the spatial tree uses all 64 rows for leaf centers. The unguarded sample counts on the lobed case were 0, 32, 0, 32. The alternative gave 17, 15, 15, 17. The first calibration scale rose from 0.0262 to 56.92 at 0.85 GHz. Even dividing the resulting allowance by four leaves a far looser absolute approximation. This is the source of both the opportunity and the risk. Solver conditioning is a separate test.
- For the analytic check, use magnetic media with radii 0.10 and 0.045 m, continuity of axial scalar and scaled normal derivative, and the outgoing second-kind Hankel function. Compare a scaled four-coefficient system for each angular mode with elimination through the shell admittance. The backscatter normalization is −4i times the alternating series with doubled positive orders. The methods and truncations at 28, 36 and 48 agree to 2.23 × 10⁻¹⁵ in complex amplitude. They share the same special functions and are not independent certification. See [modal.csv](modal.csv). This checks a passive lossy magnetic example where energy equality is inappropriate. Independent energy and bistatic reciprocity tests remain outside this study.

## Why one extra row can be necessary

Build a bipartite graph connecting each spatial leaf with each equation block that has a row there. Choosing a row covers both endpoints of its edge. For L nonempty leaves, D nonempty blocks and a maximum matching of size M, the minimum number of rows covering both sides is L + D − M. The matched edges cover 2M vertices. Each remaining vertex can use an incident edge. Conversely, for any block subset S, at least |S| rows must cover it, and the leaves outside its neighborhood each need a distinct additional row. Exhausting the subsets here gives the same lower bound as the constructed row set, independently of the matching routine.

[Layout evidence](layout) contains witnesses in tree order and 256 augmentation seeds for each of eleven actual layouts, including a 20,224-unknown layout-only test. Where the number of leaves equals the sample count, all seeds give the same membership. The seeds are not independent geometry trials. Of the eleven layouts, the 9,000, 9,024 and 17,760-unknown meshes need 65, 65 and 129 rows, respectively. Each puts the two density blocks of a single tiny core wholly in one leaf. This statement concerns simultaneous coverage and does not establish any numerical error on an omitted row.

For the six-block, 704-panel layout group the number of seeds missing at least one block was as follows.

| Second core | Original | Guard | Exchange after guard |
|---|---:|---:|---:|
| 176 panels | 27 | 12 | 0 |
| 32 panels | 196 | 196 | 0 |
| 16 panels | 227 | 227 | 0 |

A bounded exchange searches at most 32 locations in each absent block. It moves a redundant row within the same leaf where possible or accepts a donor from an oversampled leaf. It checks group counts and leaf occupancy. This is a heuristic, separate from the optimal coverage certificate. The layout replay asserted unique indices, fixed cardinality and no previously represented block or leaf lost. All six paired full solves with or without the exchange at the smaller sizes produced identical complex fields. In one pair no move was necessary. On the 9,024-unknown case the four variants give 4, 5, 4 and 6 represented blocks in order new, move, pad, extra. All four fields are bit-identical, and all fail conditioning. The 65th row costs 144,384 bytes of exact values per operator and adds 18,048 shared coefficients across calibration and validation. Metadata and workspace are additional. There is no evidence yet of a field or runtime benefit from that extra row.
