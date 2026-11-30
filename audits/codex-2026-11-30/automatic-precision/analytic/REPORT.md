# Independent cylinder and literal-polygon verification

**Shipping Automatic certified fields outside the requested peak complex-field error at both `1e-3` and `1e-4` on regular polygons, at the normal 1.5 refinement factor.** No coating, sharp reentrant notch, resonance search or experimental corner grading was involved. Three witnesses are confirmed against an independent boundary formulation and a fixed high-order GHOST solution. All six numeric changes in Claude’s custom policy were applied. The error is relative to the polygon the solver actually read.

## Three accepted P1 witnesses

Each synthetic polygon is inscribed in a circle of radius 35 mm, translated by (+11, −8) mm and run at 3 GHz over 180 distinct directions. The dielectric has εr = 3.1−0.21i and μr = 1.13−0.03i. For these controls the user input specifies six points per wavelength. Every Automatic job ran in a fresh process against unmodified production `0ebf027`. The two-polarization, phase-sensitive discrepancy is `max_angle |F−Fref| / max_angle |Fref|`, evaluated separately on each polarization. The three cases met all six gates, including the complex RMS limit of half the target and the default phase/dB floors. Linear and quadrature qualification succeeded.

| Submitted geometry | Target | P1 panels | Measured pair change | Reported fine-field estimate | Actual TE / TM (peak fraction) | Largest same-polygon difference between finest two independent references |
|---|---:|---:|---:|---:|---:|---:|
| Dielectric 30-gon | `1e-3` | 30 → 45 | `4.536e-4` | `9.071e-4` | `9.075e-4` / **`1.04738e-3`** | `1.11e-6` |
| PEC 44-gon | `1e-4` | 44 → 66 | `3.924e-5` | `7.847e-5` | **`1.05287e-4`** / `9.735e-5` | `1.34e-6` |
| Dielectric 64-gon | `1e-4` | 64 → 96 | `4.472e-5` | `8.944e-5` | `9.326e-5` / **`1.16469e-4`** | `1.41e-7` |

The reported estimate uses the change divided by `(panel ratio − 1)`. Even gating that value would have accepted each witness. With one panel per facet at the start, the saved final panel endpoints show half of the original facets retained full length. The other half each received two half-length panels. Thus a 1.5 increase in total panel count altered only part of the boundary. Two consecutive fields retain a shared discretization error. We did not attribute every part of the error to this mechanism. A factor-two check, which refined every facet, exceeded the unchanged policy for each witness even though its independently scored fine field was comfortably within target. The 1.5 and 2 trials are retained in `supplement/`, `bracket/` and `full_h/`.

## What independent enrichment found

For each witness and two adjacent passing controls, `confirm.py` reran the public solve and verified both published angular field arrays bit-for-bit. It then solved P2 and P3 using exactly the recorded final P1 panel endpoints. Every enriched solve passed GHOST’s algebraic checks. `compare_orders.py` runs the standing shipping field comparator, with the actual six supplied thresholds, on each pair of orders. P1→P2 rejected all three witnesses. The accurate 31-sided dielectric at `1e-3` was also rejected, with a measured true error of `9.840e-4`. The 56-sided accurate PEC control passed.

| Case | Largest P1→P2 change | Largest P2 true error | Largest P2→P3 change | Largest P3 true error |
|---|---:|---:|---:|---:|
| Dielectric 30 | `1.0514e-3` | `9.081e-5` | `7.755e-5` | `1.350e-5` |
| PEC 44 | `9.780e-5` | `1.772e-5` | `1.599e-5` | `1.763e-6` |
| Dielectric 64 | `1.1739e-4` | `9.050e-6` | `7.650e-6` | `1.403e-6` |

These table changes use the richer field’s peak. The shipping comparator uses the larger of the two peaks. Its outcome is recorded in `order-gates.json`. A P1→P2 peak-change-only rule would have missed PEC44. Its RMS changes on both channels were above `5e-5`, so the six-limit check rejected it. All five P2→P3 comparisons passed those six limits in both polarizations. Extra time on these small cases ranged from 0.24–0.61 s for P2 and 0.28–0.82 s for P3, one Linux numerical thread per fresh combined-process replay. Run-level wall, peak RSS and coordinate hashes are in `confirmation/`. Forcing uniform factor-two P1 as a replacement rejected all five, including both passing controls. Candidate fields saved from those refused comparisons were already below target. This supports testing a policy that can escalate order and publish a checked enriched solution. These samples do not prove a general bound for a future policy.

## Analytic circle versus the actual file

The predeclared original suite used the default density (`N=0`) and adjusted the maximum complex limit only. It contains 18 public returns across PEC/dielectric shapes, 32/96/192 facets and three policies (Standard, `1e-3`, `1e-4`); there were no wrong acceptances on the **literal polygons**. The worst numerical error across those runs was `4.931e-5`. Even the 192-facet *dielectric* can differ from the ideal smooth analytic circle by `1.071e-3` TM solely through faceting, while that published polygon solution agreed with its independent polygon reference within `4.50e-6`. Conditioning and mesh refinement on the provided file cannot verify a different curved boundary. The follow-up introduced 6 PPW as a supported coarse input and used all six tightened limits. The 64-gon was preselected in the supplementary series. The 30/44 controls were selected retrospectively to bracket a pass/fail boundary. These are counterexamples, not an incidence rate.

`common.py` evaluates independent outgoing cylindrical harmonic TE/TM solutions with full translation phase. On every oracle the 30- and 36-mode truncations agreed to roundoff. `oracle.py` solves the *identical polygon* by direct boundary-trace Nyström collocation, using the archived earlier Codex panel quadrature in `quadrature.py`, Gauss nodes, explicit jumps, outward normals and singular quadrature on its own facets. No production assembly, meshing or field normalization is reused. The references varied trial polynomial order, quadrature order and subdivision. The finest witnesses used sixth order, level-two splitting and 44-point near quadrature. Every solve checked its algebraic residual and reciprocal condition before export. A separate specified-panel shipping P3 solve with four uniform subdivisions of every original edge agreed with these finest fields within `1.94e-6` for dielectric30, `3.25e-7` for PEC44, and `2.05e-7` for dielectric64. Nominal exact-circle agreement as facets increased is a geometry-limit control; the same-polygon references established the certification failures.

## Reproduce

Start from this directory with `CHECKOUT` set to an export of production `0ebf027`. The shell scripts accept `CPU`; the original runs used core 1. They overwrite their labelled outputs. Every returned and refused run retains its literal geometry, stage fields, angle axis and timing. Refusals have final candidate fields for diagnosis but no published result. Interpretation and additions to the initial plan are in `PREREGISTRATION.md` and `SUPPLEMENT.md`.

```bash
bash native.sh "$CHECKOUT"
bash oracle.sh
bash supplement.sh "$CHECKOUT"
bash bracket.sh "$CHECKOUT"
bash confirm.sh "$CHECKOUT"
bash full_h.sh "$CHECKOUT"
OPENBLAS_NUM_THREADS=1 python compare_orders.py "$CHECKOUT" > order-gates.json
OPENBLAS_NUM_THREADS=1 python score.py > summary.json
```

Each public clock starts before reading the geometry snapshot, after imports. A reference process measures its complete numerical setup and field solution after imports. The combined-order replays record the time for each additional solve in their own paired process. Peak RSS is the Linux process high-water mark. These measurements do not cover a Windows system or a physical 32 GB desktop.
