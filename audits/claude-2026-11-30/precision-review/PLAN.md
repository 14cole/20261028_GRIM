# Plan, written before opening Codex's FINDINGS.md, reports or archived fields

Read so far: HANDOFF_TO_CLAUDE.txt (which quotes four of Codex's results), and code only from
`interfaces/solve.py`, `interfaces/guards.py`, `four-layer/guards.py`, `four-layer/preflight.py` and
`corner-grading/p1/candidate.patch`, to learn what the candidates are. Baseline: main at 0ebf027.

## Withheld fixtures (metres; mine, none taken from Codex)

| Name | Body | Material | GHz | Second code for the reference |
|---|---|---|---|---|
| notch | 5-vertex conductor with one reentrant corner: (-0.07,-0.03) (0.08,-0.035) (0.02,0) (0.075,0.04) (-0.065,0.03) | PEC | 3 | Nyström with a transparent shell |
| twin | two conductors 0.3 mm apart: [-0.06,-0.00015]x[-0.02,0.02] and [0.00015,0.05]x[-0.015,0.025] | PEC | 4 | none |
| coated_tri | conductor (-0.04,-0.02) (0.05,-0.012) (-0.01,0.035) inside (-0.06,-0.032) (0.078,-0.02) (-0.012,0.055) | eps 4-0.4j | 3.5 | Nyström |
| junction | my two-media coated wedge (mixed.py, no rod) at scale 0.6 | eps 3.2-0.15j / eps 2.4-0.1j, mu 1.5-0.2j | 3 | none |
| diel_pent | (-0.04,-0.03) (0.035,-0.035) (0.055,0.01) (0,0.045) (-0.05,0.02) | eps 2.6 | 5 | none |
| wedge | the coated wedge of the earlier study (not withheld; ordinary control) | eps 3.2-0.15j | 2.5 | Nyström |

Input encodings: every fixture with ordinary wavelength-based density (20 points per wavelength); `notch` also
with a low legal density (8) and with a coarse fixed count (8 elements per edge); `twin` also at 18.
A fixture belongs to this study only if shipping Automatic keeps it on the first-order (P1) path; others are
reported but not counted.

## Metric, references, uncertainty

- 180 monostatic angles (0, 2, ..., 358 degrees), both polarizations, stored complex amplitude.
- Error = max over angles |F - F_ref| / max |F_ref|, per polarization.
- Reference: shipping GHOST at fixed third order on two corner-graded meshes that the Automatic search never
  builds (element size and depth both changed), plus the second code where one exists. Uncertainty = the largest
  disagreement among them. A reference is admissible for a target only if its uncertainty is at most 0.2 x target.

## Policy test

Targets 1e-3 and 1e-4. Six limits scaled as in Codex's `solve.py --six-limits`: complex max = t, complex RMS =
t/2, RMS dB = 20 t, max dB = 100 t, phase RMS = 200 t degrees, phase max = 1000 t degrees. Refinement factor 1.5.
Three routes, each a fresh process, every attempted solve charged in wall time and peak RSS:

- S: shipping Automatic, certified entry, unchanged.
- A: second order on the submitted density and on the 1.5-fold refined density, the shipping pair comparison,
  publish the fine second-order field.
- B: second and third order on the same submitted mesh, the shipping pair comparison between them, publish the
  third-order field.

Condition, quadrature, material and angle checks stay on in all three (strict quality gate).
Outcome per (fixture, encoding, target, route): refusal; correct publication (error + uncertainty <= target);
wrong publication (error - uncertainty > target); otherwise undecided.
A route is supported on these fixtures at a target only with zero wrong publications. One wrong publication
falsifies it. Refusals are counted and costed, not excused.

## Corner-spacing check

Bodies: `twin` (narrow gap), my 0.5 mm coated gap, `junction`, and the mixed body at 15 GHz where four layers
regressed. Input graded 0, 2, 4, 8, 12 layers toward every corner and junction, through shipping Automatic at
both targets. For each graded input: the guard's verdict on the realized first mesh (first panel length along
every ray from every protected vertex, graded against ungraded), the conditioning gate's verdict, and the true
error against the reference.
Harmful grading: worst-polarization error more than 1.25 x the ungraded error. Beneficial: less than 0.8 x.
Reported: harmful caught, harmful missed, beneficial discarded, beneficial passed, and the cost of a job where the
guard passes and the condition gate then refuses (graded attempt plus ungraded rerun).

## P1 quadrature repair (f46096f), judged separately

Integrate only if all hold on a patched copy of main:
1. my steep-graded first-order inputs that did not return in 240 s now finish and pass the quality gate, with
   errors within a factor 3 of the same input at second order's neighbours (ratio 0.5, same layers, first order);
2. on at least eight ordinary first-order runs (including a narrow gap and a dielectric) the fields change by at
   most 1e-8 of peak;
3. no wall-time increase above 10% on those runs (median of three);
4. Codex's bounded regression passes; any existing GHOST tests touching the changed functions pass.

## Not available

No Windows machine and no 32 GB desktop. This host: Linux container, 4 cores, about 15 GiB.
