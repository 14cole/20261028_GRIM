# Independent review of the discretization-frontier study

Production baseline: main `394f7826bd80e69c71cd0d749424bcf45331c0be`. Codex branch `codex/ghost-discretization-frontier-2026-11-30` at `bbbccc0`. The plan (`PLAN.md`, commit `20589aa`) fixed fixtures, metric, thresholds and charged costs before I opened any Codex report, result table or the archive. Main is unchanged; nothing here touches the release.

## Decisions

1. **Connected mixed-material body: do not start a compact implementation.** No single code exists that combines a resonance-safe equation, corner-local compression and both-face refinement on a mixed-material body. Codex's corner-compressed solver refuses my held-out coated body. Its parts work separately on conductors, and each part fails alone.
2. **Refining one local dimension does disguise the field error.** In Codex's own unmodified gap case, deeper corner refinement alone changed the field by 6.4e-5 while the TE error was 0.29. Refining all three dimensions together was safe on four held-out coated cases and then published a wrong answer on a conductor gap. I stopped the controller there.
3. **Separated polygons: do not start a compact implementation for clusters of this size.** Per-body maps were never wrong in my runs, but at the 1e-3 target shipping Automatic was already correct and cheaper on five of six cases. The maps only win at 1e-4, where shipping refuses.
4. **The counterexample that most changes my decision** is the conductor gap: the all-dimension controller's change was 2.3e-4 and the TE error 1.26e-3, so a 1e-3 publication would have been wrong.

Metric throughout: maximum over 180 monostatic angles (0–358° in 2° steps) of |F − F_ref| / max|F_ref| on the stored complex field, per polarization. Targets 1e-3 and 1e-4.

## Test 1: connected mixed-material body

### Fixture and references

`held`: a four-sided conductor core in a coating split into two media (2.8−0.2j; and 4.5−0.3j with permeability 1.3−0.15j), four junctions, and a 0.4 mm coating gap along 28 mm of the core's lower edge (`inputs/held.geo`, `t1_fixture.py`).

Frequencies: 3.0 GHz, f* = 4.347601666 GHz and f*(1+1e-3). f* is the lowest interior Dirichlet mode of the outer contour at the air wavenumber, located before any field run from the smallest singular value of my Nyström operator (1.05e-8 at f*; `results/t1_fstar.json`).

The reference is the shipping solver at fixed third order on three meshes. It is a single code; I have no second implementation for a body with junctions.

| Frequency | Graded λ/5, 8 layers vs graded λ/8, 12 layers (TE / TM) | Uniform 160 points per wavelength vs graded λ/8 (TE / TM) |
|---|---|---|
| 3.0 GHz | 5.4e-7 / 1.9e-7 | 1.2e-6 / 6.4e-7 |
| f* | 3.8e-8 / 2.9e-8 | 1.3e-6 / 6.0e-7 |
| f*(1+1e-3) | 3.8e-8 / 2.9e-8 | 1.3e-6 / 6.0e-7 |

Reference cost: 6.9–7.2 s / 511–544 MiB for the graded λ/8 mesh; 54.5 s / 3,613 MiB at 3.0 GHz and 106–137 s / 7,250–7,270 MiB at the two upper frequencies for the uniform mesh.

### Shipping Automatic on the held body

| Frequency | Standard and 1e-3 limits: error TE / TM | Cost | 1e-4 limits |
|---|---|---|---|
| 3.0 GHz | 2.6e-4 / 7.3e-5 | 2.7 s / 163 MiB | refused, 2.9 s / 161 MiB |
| f* | 2.6e-4 / 7.6e-5 | 2.9 s / 169 MiB | refused, 3.0 s / 168 MiB |
| f*(1+1e-3) | 2.7e-4 / 7.6e-5 | 3.0 s / 172 MiB | refused, 3.2 s / 170 MiB |

Shipping was correct at 1e-3 and refused honestly at 1e-4. The interior mode had no visible effect: the errors at f* match those 0.1% away.

### Codex's solver on the held body

Their unmodified readers refuse the literal file (`results/t1cx_refusal.json`, `results/t1cx_refusal_fixed.json`):

- `experiment.read_literal_pec`: `ValueError: only literal closed PEC lines supported`
- `transmission.read_material`: `ValueError: properties: 3 1 0 2 0` (the second medium; on the points-per-wavelength file it stops earlier at `properties: 3 -20 0 1 0`)

So the candidate combination was compared on Codex's own conductor cases instead, against my independent references.

### Codex's unmodified gap and resonance runs against my references

I ran `run.py --subset twin`, `run.py --subset square` and `run_gap.py` unmodified (34 fields; 19.1 s / 429 MiB, 10.2 s / 198 MiB and 30.3 s / 494 MiB for the three scripts, process tree).

References are my own Nyström solver (order 12, depth 16). For the gap case I added a second code, the shipping solver at fixed third order with both gap faces refined 16×; the two agree to 2.1e-6 TE and 3.9e-9 TM. For the square the two Nyström refinements agree to 1.9e-8.

| Codex gap run (two rectangles 0.4 mm apart, 5 GHz) | TE error | TM error |
|---|---|---|
| Corner-compressed, 3 panels per edge, depth 12 | 2.9e-1 | 1.9e-2 |
| Same, depth 18 | 2.9e-1 | 1.9e-2 |
| Same, depth 12, cross-gap quadrature 24 | 3.1e-2 | 8.6e-5 |
| Same, depth 24, cross-gap quadrature 24 | 3.1e-2 | 1.6e-5 |
| Depth 12, cross-gap 24, both faces ×32 | 3.1e-5 | 7.2e-5 |
| Depth 18, cross-gap 24, both faces ×32 | 7.7e-6 | 8.0e-6 |
| 40 panels per edge, depth 15, order 10 | 3.6e-6 | 7.4e-7 |
| Shipping, 160 panels per edge | 2.2e-6 | 2.9e-7 |
| Shipping Standard on the stock file | refused | refused |

This confirms Codex's reported 28.8%, 3.11% and "below 0.001%" figures against a reference they did not build.

| Codex square run | TE error | TM error |
|---|---|---|
| Corner-compressed at the exact interior mode, depth 9 and 18 | 5.4e-1 | 8.0e-1 |
| Corner-compressed 1e-4 above the mode, depth 9 / 18 | 1.9e-7 / 8.6e-9 | 4.2e-2 / 6.4e-4 |
| Shipping at the exact mode, 50 / 85 panels per edge | 7.2e-6 / 3.5e-6 | 2.6e-6 / 1.3e-6 |

Their corner-compressed solver uses equations that fail at the interior mode; shipping does not. My own Nyström TE solution with the plain second-kind equation is also wrong there by 0.73, and correct with interior extinction rows.

### Does refining one dimension disguise the error?

Yes. "Disguised" means the change between the pair is at or below the target while the finer field's error is above it.

| Pair (Codex's own runs unless noted) | Dimension changed | Change TE / TM | Fine error TE / TM | Error ÷ change (TE) |
|---|---|---|---|---|
| Gap, depth 12 → 18 | corner depth only | 6.4e-5 / 4.1e-4 | 2.9e-1 / 1.9e-2 | 4,500 |
| Gap with cross-gap quadrature 24, depth 12 → 24 | corner depth only | 3.7e-5 / 1.0e-4 | 3.1e-2 / 1.6e-5 | 830 |
| Gap, cross-gap quadrature 12 → 24 | gap quadrature only | 2.4e-3 / 3.1e-6 | 3.1e-2 / 8.6e-5 | 13 |
| Square at the exact mode, depth 9 → 18 | corner depth only | 7.8e-2 / 8.1e-6 | 5.4e-1 / 8.0e-1 | TM: 98,000 |
| Held body, shipping third order, outer gap face ×1 → ×2 (mine) | one gap face only | 7.4e-10 / 4.4e-10 | 5.4e-7 / 1.9e-7 | 720 |
| Held body, layers 8 → 12 at λ/5 (mine) | corner layers only | 1.6e-8 / 9.7e-9 | 5.3e-7 / 2.0e-7 | 33 |

The first two rows would pass a 1e-3 check with a 29% or 3% error. On the held body the same mechanism appears, but all errors were far below 1e-4, so nothing was disguised at either target (14 pairs, `results/t1_score.json`). Refining only the outer gap face changed nothing; refining both faces moved the field by 4.9e-7 and cut the TE error from 5.4e-7 to 9.3e-8.

### Prospective all-dimension controller

The plan allowed a controller only if the single-code spread was at most 2e-5 with no wrong publication; that held. The rule, written in `run_t1_ctrl.sh` before the runs: fixed third order; coarse = λ/5, 4 corner layers, faces ×1; fine = λ/8, 8 layers, both gap faces ×2; publish the fine field if the change is at most half the target.

| Case | Change TE / TM | Fine error TE / TM | Cost | Outcome at 1e-3 / 1e-4 |
|---|---|---|---|---|
| Held at f* | 4.5e-6 / 1.8e-6 | 4.3e-9 / 1.6e-9 | 6.6 s / 403 MiB | correct / correct |
| Held at f*(1+1e-3) | 4.5e-6 / 1.8e-6 | 4.3e-9 / 1.6e-9 | 6.5 s / 414 MiB | correct / correct |
| Held with 0.1 mm gap, 3 GHz | 4.1e-6 / 2.3e-6 | 1.4e-8 / 8.3e-8 | 5.8 s / 360 MiB | correct / correct |
| Held with 0.02 mm gap, 3 GHz | 4.1e-6 / 2.3e-6 | 3.0e-8 / 1.4e-7 | 6.1 s / 361 MiB | correct / correct |
| Codex's conductor gap, 5 GHz | 2.3e-4 / 2.7e-6 | 1.26e-3 / 8.4e-8 | 3.9 s / 174 MiB | **wrong** / refused |

The conductor gap was added after the four held cases, with the rule unchanged. Its fine field is slightly worse than the coarse one (1.26e-3 against 1.04e-3), so the pair change understates the error by 5.5×. Doubling the face resolution is not enough when the faces are 0.4 mm apart in air; 16× was needed for the reference. I stopped the controller here.

## Test 2: separated asymmetric polygons

### Fixtures, methods and references

Four conductor shapes with straight edges, 5 GHz unless stated (`t2_fixtures.py`, `inputs/*.geo`):

| Case | Bodies | Distinct shapes | Smallest enclosing-disk gap |
|---|---|---|---|
| rep3 | 3 | 1 | 21.8 mm |
| uniq3 | 3 | 3 | 22.0 mm |
| mix5 | 5 | 3 | 15.0 mm |
| near (rotated pair) | 2 | 2 orientations | 1.0 mm, 2% of the disk diameter |
| overlap (physically disjoint) | 2 | 2 | −29.8 mm |
| cluster7 (random, non-repeating; 5 and 10 GHz) | 7 | 7 | 9.4 mm |

- **My maps** (`tmap.py`): local maps built directly from scaled regular waves and boundary moments on my Nyström discretization; ladder (L, order, depth) = (8,6,6), (12,8,8), (16,8,12).
- **Codex's maps**: `multipole/proxy/direct_moments.py` unmodified on my literal files; ladder (L, panels per edge) = (8,12), (12,24), (16,48).
- **Acceptance** for both: publish a level if the change from the previous level is at most half the target in both polarizations, otherwise retry; refuse after the last level. All levels are charged.
- **Reference**: monolithic Nyström at (order 12, depth 16), spread measured against (8, 12). The seven-body reference at (12, 16) was killed at 13.6 GiB, so I used (10, 14); this departs from the plan.

### Results

Errors are TE / TM; cost is wall time from interpreter start and process-tree peak memory.

| Case | Reference spread TE / TM | Reference cost | Target | Shipping Automatic | My maps | Codex direct moments (my ladder) | Explicit grouping |
|---|---|---|---|---|---|---|---|
| rep3_5 | 1.8e-08 / 2.3e-08 | 226 s / 1906 MiB (12_16) | 1e-3 | 4.8e-04 / 1.8e-04, 1.7 s / 144 MiB | 7.3e-07 / 8.6e-07, 1.0 s / 92 MiB, level 1 | 1.9e-04 / 8.1e-05, 5.3 s / 123 MiB, level 1 | — |
| rep3_5 | 1.8e-08 / 2.3e-08 | 226 s / 1906 MiB (12_16) | 1e-4 | refused, 1.1 s / 142 MiB | 7.3e-07 / 8.6e-07, 1.2 s / 93 MiB, level 1 | refused, 11.8 s / 123 MiB | — |
| uniq3_5 | 1.5e-07 / 1.3e-07 | 204 s / 1866 MiB (12_16) | 1e-3 | 8.9e-04 / 2.8e-04, 1.2 s / 136 MiB | 3.9e-06 / 3.4e-06, 2.4 s / 104 MiB, level 1 | 1.5e-04 / 4.4e-05, 11.4 s / 129 MiB, level 2 | — |
| uniq3_5 | 1.5e-07 / 1.3e-07 | 204 s / 1866 MiB (12_16) | 1e-4 | refused, 1.3 s / 144 MiB | 1.5e-07 / 1.2e-07, 6.0 s / 153 MiB, level 2 | refused, 11.4 s / 129 MiB | — |
| mix5_5 | 1.1e-07 / 1.5e-07 | 966 s / 5022 MiB (12_16) | 1e-3 | 5.7e-04 / 4.1e-04, 1.5 s / 146 MiB | 3.6e-06 / 4.7e-06, 2.7 s / 110 MiB, level 1 | 8.2e-05 / 6.1e-05, 22.7 s / 129 MiB, level 2 | — |
| mix5_5 | 1.1e-07 / 1.5e-07 | 966 s / 5022 MiB (12_16) | 1e-4 | refused, 1.4 s / 140 MiB | 1.2e-07 / 2.8e-07, 6.1 s / 153 MiB, level 2 | refused, 22.7 s / 129 MiB | — |
| near_5 | 1.8e-08 / 1.3e-08 | 54 s / 904 MiB (12_16) | 1e-3 | 6.3e-04 / 1.3e-04, 1.0 s / 132 MiB | refused, 3.4 s / 126 MiB | refused, 7.6 s / 123 MiB | 7.3e-07 / 5.2e-07, 5.1 s / 182 MiB, level 1 |
| near_5 | 1.8e-08 / 1.3e-08 | 54 s / 904 MiB (12_16) | 1e-4 | refused, 0.9 s / 142 MiB | refused, 3.6 s / 126 MiB | refused, 7.6 s / 123 MiB | 7.3e-07 / 5.2e-07, 5.4 s / 182 MiB, level 1 |
| overlap_5 | 4.4e-08 / 2.0e-08 | 54 s / 906 MiB (12_16) | 1e-3 | refused, 0.9 s / 138 MiB | refused, 0.4 s / 58 MiB | refused, 1.8 s / 86 MiB | 1.7e-06 / 8.2e-07, 5.3 s / 182 MiB, level 1 |
| overlap_5 | 4.4e-08 / 2.0e-08 | 54 s / 906 MiB (12_16) | 1e-4 | refused, 1.0 s / 140 MiB | refused, 0.3 s / 58 MiB | refused, 1.8 s / 86 MiB | 1.7e-06 / 8.2e-07, 5.4 s / 182 MiB, level 1 |
| cluster7_5 | 5.7e-07 / 5.9e-07 | 1904 s / 7722 MiB (10_14) | 1e-3 | 9.1e-04 / 4.6e-04, 1.5 s / 142 MiB | 1.4e-05 / 1.3e-05, 6.5 s / 129 MiB, level 1 | 2.5e-04 / 9.9e-05, 18.3 s / 135 MiB, level 1 | — |
| cluster7_5 | 5.7e-07 / 5.9e-07 | 1904 s / 7722 MiB (10_14) | 1e-4 | refused, 1.6 s / 156 MiB | 5.7e-07 / 5.9e-07, 16.3 s / 210 MiB, level 2 | refused, 44.2 s / 135 MiB | — |
| cluster7_10 | 3.2e-07 / 3.4e-07 | 1903 s / 8209 MiB (10_14) | 1e-3 | 7.1e-04 / 1.9e-04, 2.5 s / 160 MiB | 6.7e-06 / 7.5e-06, 8.4 s / 135 MiB, level 1 | 1.1e-04 / 4.4e-05, 53.5 s / 135 MiB, level 2 | — |
| cluster7_10 | 3.2e-07 / 3.4e-07 | 1903 s / 8209 MiB (10_14) | 1e-4 | refused, 1.9 s / 152 MiB | 3.2e-07 / 3.4e-07, 20.0 s / 224 MiB, level 2 | refused, 53.5 s / 135 MiB | — |

Outcomes across the six cases that are not refusals by design:

| Method | 1e-3: correct / wrong / refused | 1e-4: correct / wrong / refused |
|---|---|---|
| Shipping Automatic | 6 / 0 / 0 | 0 / 0 / 6 |
| My maps | 5 / 0 / 1 | 5 / 0 / 1 |
| Codex direct moments, my ladder | 5 / 0 / 1 | 0 / 0 / 6 |

- **No wrong publication** from either map implementation.
- **Cost at 1e-3**: shipping was correct and cheaper than my maps everywhere except rep3, and 3–21× cheaper than Codex's maps.
- **At 1e-4** shipping refused every case. My maps published five of six with errors at or below 9e-7; Codex's maps published none, because their local solver is first order and converges slowly.
- **The near pair** defeated both map implementations: at L = 16 the error was still 5e-4. Both refused correctly.
- **The overlap pair** was refused by both (`Refusal: enclosing disks intersect`; `ValueError: circumscribing disks intersect`). Explicit grouping into one monolithic group, charged in full, gave 1.7e-6 in 5.3 s / 182 MiB.
- **Agreement between the two map codes**: the scaled coupled systems have the same condition numbers to two digits (for example 8.3 / 21.3 on mix5), although the local solvers share nothing.

### Assembly, translations and retries (my maps, 1e-4 run)

| Case | Level (L, order, depth) | Distinct maps | Local unknowns | Local assembly s | Translations | Coupled size | Condition TE / TM | Error TE / TM |
|---|---|---|---|---|---|---|---|---|
| rep3_5 | (8, 6, 6) | 1 | 312 | 0.19 | 6 | 51 | 4.0 / 5.7 | 1.4e-05 / 2.7e-05 |
| rep3_5 | (12, 8, 8) | 1 | 544 | 0.59 | 6 | 75 | 4.0 / 5.7 | 7.3e-07 / 8.6e-07 |
| uniq3_5 | (8, 6, 6) | 3 | 912 | 0.63 | 6 | 51 | 4.5 / 5.2 | 7.0e-05 / 6.5e-05 |
| uniq3_5 | (12, 8, 8) | 3 | 1600 | 1.62 | 6 | 75 | 4.5 / 5.2 | 3.9e-06 / 3.4e-06 |
| uniq3_5 | (16, 8, 12) | 3 | 2368 | 3.39 | 6 | 99 | 4.5 / 5.2 | 1.5e-07 / 1.2e-07 |
| mix5_5 | (8, 6, 6) | 3 | 912 | 0.57 | 20 | 85 | 8.3 / 21.3 | 3.3e-05 / 1.3e-04 |
| mix5_5 | (12, 8, 8) | 3 | 1600 | 1.57 | 20 | 125 | 8.3 / 21.4 | 3.6e-06 / 4.7e-06 |
| mix5_5 | (16, 8, 12) | 3 | 2368 | 3.56 | 20 | 165 | 8.3 / 21.4 | 1.2e-07 / 2.8e-07 |
| near_5 | (8, 6, 6) | 2 | 624 | 0.37 | 2 | 34 | 3.2 / 3.5 | 3.6e-03 / 3.0e-03 |
| near_5 | (12, 8, 8) | 2 | 1088 | 0.89 | 2 | 50 | 3.3 / 3.6 | 1.2e-03 / 3.0e-04 |
| near_5 | (16, 8, 12) | 2 | 1600 | 1.98 | 2 | 66 | 3.3 / 3.6 | 5.0e-04 / 1.4e-04 |
| cluster7_5 | (8, 6, 6) | 7 | 2520 | 1.40 | 42 | 119 | 5.9 / 14.4 | 1.1e-04 / 1.1e-04 |
| cluster7_5 | (12, 8, 8) | 7 | 4480 | 4.56 | 42 | 175 | 5.9 / 14.4 | 1.4e-05 / 1.3e-05 |
| cluster7_5 | (16, 8, 12) | 7 | 6720 | 9.88 | 42 | 231 | 5.9 / 14.4 | 5.7e-07 / 5.9e-07 |
| cluster7_10 | (8, 6, 6) | 7 | 2700 | 1.95 | 42 | 119 | 8.3 / 11.7 | 7.1e-05 / 6.3e-05 |
| cluster7_10 | (12, 8, 8) | 7 | 4720 | 5.62 | 42 | 175 | 8.3 / 11.7 | 6.7e-06 / 7.5e-06 |
| cluster7_10 | (16, 8, 12) | 7 | 6960 | 11.94 | 42 | 231 | 8.3 / 11.7 | 3.2e-07 / 3.4e-07 |

Local assembly dominates: 9.9 of 16.3 s on cluster7 at the last level. Translations and the coupled solve are negligible at these sizes (coupled system at most 231 unknowns). Repetition helps exactly as expected: rep3 builds one map (0.59 s) where uniq3 builds three (1.62 s).

Codex's level data on my inputs are in `results/t2cx_score.json`; their errors fall roughly by 3× per level and never reach 1e-4 targets within the ladder.

### What the maps are actually worth

The maps are far cheaper than a *monolithic Nyström* solve at the same local resolution: 16.3 s / 210 MiB against 609 s / 3,758 MiB on cluster7 at 5 GHz. They are not cheaper than shipping Galerkin at the accuracy shipping can certify. The 1e-4 advantage comes from the high-order local solver, not from the decomposition.

## Cross-analysis of Codex's archive

The archive SHA-256 matches `ARCHIVE.json` (`0e9e6c46…`, 3,130 files).

- **Corner fields**: all 34 archived twin and square fields were reproduced by my rerun. 30 agree to 4e-14, two to 3e-12, and the two at the exact interior mode differ by 9.5e-4 and 1.8e-3, as expected for a near-singular system (`results/cross_corner.json`).
- **Their separated pair** (`near`, a conductor and a dielectric polygon): I built a graded third-order reference on my own mesh with the shipping solver (spread 3.0e-8 / 4.9e-9). Their archived fields at 6, 12, 24 and 48 panels per edge have TE errors 5.6e-4, 1.8e-4, 3.4e-5 and 1.3e-5. The first two match their table. Their last two rows (1.65e-5, 1.17e-5) are limited by their reference: their "fine" monolithic field is itself 2.4e-5 from mine. Against my reference their method converges monotonically (`results/cross_multipole_near.json`).
- Raising L from 12 to 48 at 6 panels per edge moves their error only in the fourth digit, which confirms their statement that the remaining error is spatial.

## Would either result warrant a compact internal implementation?

**Connected body: no.** The candidate cannot run a mixed-material body, and its conductor version needs three separate safeguards, each of which hid a large error when absent. Shipping at fixed third order already reached 1e-7 on the held body in about 6 s. Zero of my three mixed-material fixtures qualify today because the candidate refuses them.

**Separated bodies: not at this scale.** By my decision rule the maps needed zero wrong publications at 1e-3 (met), qualification on at least two thirds of cases (met: five of six), and charged cost below certified GHOST (not met: one of five at 1e-3). A case for it would need jobs with many bodies or many repeats, where local assembly is reused; my largest fixture had seven.

## Limits

- The held-body reference is one code at three meshes. The uniform reference at f*(1+1e-3) was killed for memory while another job ran and was rerun alone; the killed record is in `results/t1_killed/`.
- Test 2 uses conductors only; my Nyström solver has no dielectric bodies. Codex's dielectric pair was checked only against the shipping solver on my mesh.
- Some cheap jobs ran while a long reference job held two of four cores; their wall times may be a few percent high. Test 2 map and shipping timings ran alone.
- The controller's conductor-gap case was added after its first four results.
- Linux only, 4 cores, 15 GiB. Windows and a 32 GB desktop are untested.

## Reproduce

```bash
cd audits/claude-2026-11-30/frontier-review
export GRIM_ROOT=<export of main 394f782>
bash run_t2_mine.sh                                   # references, my maps, shipping, grouping
bash run_t2_codex.sh <copy of Codex multipole tree with inputs/*.geo in local/> $GRIM_ROOT
python score_t2.py; python score_t2cx.py; python tables.py
PYTHONPATH=../../claude-2026-11-29/discretization-study/vendor python t1_fstar.py
bash run_t1.sh; python score_t1.py; bash run_t1_ctrl.sh
PYTHONPATH=../../claude-2026-11-29/discretization-study/vendor python cx_ref.py 12 16
python score_t1cx.py <Codex localcorner/results after their run.py and run_gap.py>
python -I cross_corner.py <archive localcorner/results> results/t1cx/raw results/cxref results/cross_corner.json
python cross_multipole.py <their near.geo> near 5 <archive multipole/proxy/results> results/cross_multipole_near.json
```

Raw complex fields for every run are in `results/` (`.npz`), with a process-tree record (`.tree.json`) beside each.
