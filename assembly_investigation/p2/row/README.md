# Five-sphere row

This free-space control isolates three-dimensional interactions among neighbors. Each sphere is a perfect conductor of radius 0.5 in. Centers lie at −2, −1, 0, 1 and 2 times the pitch on x. The incidence sweep is 3 GHz at zero elevation. Azimuth zero is end-on. A fastener joined to skin has a different scattering problem. The numerical thresholds here cannot be transferred to a fastener, two seams or a wing.

Run `python solve_row.py` here in the Part 1 cluster environment, then `python compare_row.py` in the GRIM environment. Use one BLAS thread. The first script borrows the Part 1 multipole machinery and translates each unique separation once. It solves Maxwell's equations simultaneously for all five spheres, then separately for a single, an adjacent pair, a pair at double pitch, and a triple. Degree 6 is compared with degree 9 at the two smallest pitches and degree 8 elsewhere. Against the closed 39-term isolated sum the worst relative complex error was 3.32e-8. The 180-degree rotation check differed by at most 1.07e-9 m and VV and HH agreed end-on to 3.01e-16 m.

The second script shifts each block to its actual location with the round-trip phase. It builds all four methods at each pitch through Part 1's fixed adapter, with the first term as the body and the four remaining terms as fixed files. This tests coherent addition without assumptions about point placement. Each file contains a complex amplitude. The diagnostics report the difference from direct arithmetic in meters. The per-look table gives predicted minus reference in dB, depth below the peak of that pitch and polarization, and changes under refinement. A look counts if the reference moves less than 0.5 dB.

## What to subtract

Write S for each isolated response, P for each adjacent pair, T for a consecutive triple and G for the two outside spheres of that triple solved together. Keep the original positions throughout.

- **Isolated** uses S at every location.
- **Literal** puts P minus the adjacent single at each end, and T minus G at each interior point. This is the direct response change on inserting each sphere. Summing those changes counts the same adjacent pair interaction at both of its ends.
- **Pairs** computes C = P minus both singles, and gives half C to each endpoint of that pair. Start each file with its own S.
- **Balanced** starts with Pairs. At each interior point add T minus the two overlapping pairs plus the center single. This adds interactions spanning three consecutive sites, including coupling across the middle. The five files then sum exactly to the three triples minus their two overlapping pairs. The script checks that equality independently. No pair at double pitch is needed for this version.

Even the last approximation omits contributions that span four or five sites. Reuse of translated files depends on uniform pitch and an unchanged environment. A discontinuity at one site breaks that assumption. The mode limits and number of solves describe this experiment only.

## Checks by depth below peak

| Maximum depth | Looks | Isolated within 3 dB | Literal | Pairs | Balanced |
|---|---:|---:|---:|---:|---:|
| 10 dB | 2,304 | 2,248 | 2,092 | 2,296 | 2,304 |
| 20 dB | 5,966 | 5,462 | 5,460 | 5,856 | 5,938 |
| All | 7,200 | 6,292 | 6,288 | 6,864 | 7,052 |

At pitch 1.125 in, VV 76 degrees, the reference is 9.37 dB below peak. Literal subtraction changes the isolated +3.96 dB error to −9.16 dB. Balancing the same local neighborhoods gives −0.88 dB. It takes one single, one pair and one triple at the chosen pitch. A counterexample occurs at 3 in, VV 58 degrees, 34.60 dB down. There, the isolated result misses by +7.33 dB and balancing misses by −21.77 dB.

Six inches passes at every sampled angle after balancing, yet 8 in misses eight looks. A spacing threshold inferred from the first complete pass would fail. Assembly agrees with direct complex addition to 2.01e-16 m across these builds. The largest reference change under refinement is 0.00910 dB.
