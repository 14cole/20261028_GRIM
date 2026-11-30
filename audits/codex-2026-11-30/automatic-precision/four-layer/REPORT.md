# Why four layers regressed in Automatic

Four input layers **coarsened the actual first panel at most corners** on each of Claude's three 15 GHz fixtures. GHOST already clusters panels near physical corners. Pre-splitting a side restricts that clustering to the short drawing primitive that still touches the corner. Integer rounding can leave that primitive with a single panel. A density specified per wavelength on the input therefore does not imply that adding drawn corner points refines the native partition. Conversely, eight layers produced sufficiently short input pieces to recover accuracy on all three cases. An independent 6 GHz coating improved with four layers. Counting layers alone is a poor selection rule.

We ran public Automatic on `0ebf027`, in a fresh Linux process per job, one thread pinned to CPU 4, both physical polarizations and all 180 monostatic directions from 0° through 358°. Before reading the new Claude data we recorded `PREREGISTRATION.md` and ran our own 6 GHz fixture. We then regenerated the 15 GHz `.geo` files using Claude's exact `c20b1e9` geometry routines. The tracer captures every trial's fields, panels, degree, native gate, condition estimates, elapsed time and process peak. A trace’s `wall` starts after Python imports and parsing and includes the native solve and public export. Peak RSS includes startup. Host load varied during the study. The comparisons of trial count, realized spacing and field differences are stronger than ratios of single wall-clock observations.

## Mesh, search and output

In `tools/GHOST/ghost_backend/twod/adaptive_geometry.py`, `protected_vertices` identifies physical bends, open ends and junctions. `panel_parameters` rounds the coarsened wavelength-based count separately for each drawing primitive. When both ends are protected it clusters by a cosine map; for one protected end it uses a power of 1.7. Collinear joins are ordinarily unprotected. On all three 15 GHz cases, every L0/L4/L8 search started at coarsening factor 8 and compared P2 and P3 on identical realized partitions. The initial L4 had *fewer* panels than L0. At the wedge, the maximum regular span fell slightly from 5.304 to 5.194 mm even as the median corner-adjacent span increased almost fourfold. These observations distinguish loss of localized resolution from wholesale growth of every interval.

|15 GHz case, layers|Initial→accepted panels|Initial→accepted median corner panel, mm|Largest complex change in successive gate(s)|Published TE / TM error, peak-normalized|Solve wall s / peak MiB|
|---|---|---|---|---|---|
|Wedge, 0|300→300|0.653→0.653|0.000941|0.000258 / 0.000238|4.53 / 204|
|Wedge, 4|248→420|2.504→1.243|0.004041, 0.001580|0.000548 / 0.000399|8.80 / 299|
|Wedge, 8|322→322|0.272→0.272|0.000674|0.000102 / 0.000060|5.90 / 221|
|Mixed ×1, 0|421→421|0.601→0.601|0.000712|0.000485 / 0.000204|7.92 / 330|
|Mixed ×1, 4|366→534|1.780→0.844|0.002435, 0.000639|0.001316 / 0.000612|13.94 / 449|
|Mixed ×1, 8|510→510|0.188→0.188|0.000215|0.0000557 / 0.0000273|11.28 / 437|
|Mixed ×2, 0|850→850|0.311→0.311|0.000225|0.000183 / 0.0000895|29.07 / 963|
|Mixed ×2, 4|672→967|1.526→0.824|0.002865, 0.001389|0.000646 / 0.000410|46.29 / 1,216|
|Mixed ×2, 8|780→780|0.375→0.375|0.000162|0.0000920 / 0.0000426|24.56 / 850|

These are Standard jobs with an internal hp maximum complex-change threshold of 0.002. At L4 the first comparison failed that threshold on each shape. Automatic paid for an additional P3 solve with coarsening factor 5⅓ and local marks. It then accepted the new P3-to-P3 comparison. On the scaled mixed body the final L4 condition estimate (21,562) was even *lower* than L0 (26,027). Ill-conditioning did not cause these three extra trials. The mixed ×1 L4 field exceeded an external 0.001 accuracy goal; that external goal is tighter than Standard’s hp change gate.

Errors compare against Claude's archived reference on exactly the same directions and native complex-field convention. The mixed ×1 and ×2 reference uncertainty estimates were `1.3e-5 / 2.8e-6` and `2.8e-5 / 1.0e-5`, respectively. The wedge carried a cross-method reference. This part independently reruns Claude's fixtures using his reference fields. The independent input and reference below test generality.

## Controlled intervention

We replayed each realized L4 partition explicitly at P3, then shortened only the first interval on each original edge end wherever the ungraded mesh had a shorter one. We moved the existing first interior knot toward the vertex. The other interior knots and all physical vertices stayed fixed. The mesh-generation input requested five points/wavelength under the measured local P3 coarsening. This allows the native maximum-length and numerical checks to operate. Re-encoding the panel partition as `N=1` initially hit the shipping gross explicit-density floor on long elements, so the original attempts are archived in `explicit_count_pilot/`. A replaced knot can lengthen the adjacent interval and provoke additional native splits. The accepted wedge and mixed ×1 controls retained the exact original panel counts.

- On the published mixed ×1 L4 mesh, the untouched replay retained the same ordered 534 panels, segment ownership and P3 basis. Coordinates agreed within `2.78e-17` m. Its TE error was `0.001315865586`, the same value as the original Automatic result to these digits. Moving 34 end-adjacent knots at the same 534 panels lowered TE/TM from `1.316e-3 / 6.116e-4` to `4.819e-4 / 1.972e-4`, close to the 421-panel ungraded result. The discrete gate continued to pass; the maximum estimate rose from 7,700 to 10,602. On the *initial* 366-panel L4 P3 trial, the same intervention lowered the worst error from `1.931e-3` to `4.796e-4`, with 386 realized panels after the native length checks.
- On the published wedge, moving 19 end-adjacent knots preserved all 420 P3 panels. TE/TM fell from `5.480e-4 / 3.987e-4` to `1.652e-4 / 1.571e-4`. The untouched replay's maximum coordinate discrepancy was `4.17e-17` m. On its initial L4 P3 trial, the intervention required 258 instead of 248 realized panels and lowered the worst error from `2.109e-3` to `1.558e-4`.
- On the scaled mixed body, moving 35 end-adjacent knots on the accepted L4 P3 mesh preserved all 967 panels. TE/TM fell from `6.457e-4 / 4.096e-4` to `1.687e-4 / 8.325e-5`, close to the 850-panel ungraded result. The original and frozen P3 fields agreed within `1.98e-13` of peak, while their panel coordinates agreed within `5.56e-17` m. The largest condition estimate of the moved mesh was 23,586, within the production gate. The optional initial-mesh redistribution replay was stopped after 152 s with a recorded high-water peak of 4,257 MiB. This bounded failure supplies no field score and its internal cause was not established. `guards.json` and `interventions/` retain the completed replay results and the bounded-run record.

The matched interventions are evidence that the changed corner-adjacent spacing was a major contributor to the error. These fixed-P3 replays retained discrete system quality gates. Automatic certification was measured in the unmodified runs above; it is a separate operation from the intervention.

## Independent shape and conditioning control

Our asymmetric 6 GHz fixture is a five-edge dielectric coating around a four-edge offset PEC body, with complex relative permittivity `3.15−0.085i` and permeability `1.09−0.025i`. The independent reference uses fixed P3 meshes uniformly divided into 56 and 84 intervals per original edge, each with six additional dyadic locations at the ends. Those reference fields differed by `6.0e-7` TE and `8.2e-7` TM across all 180 directions. Changing the finer reference to P2 changed it by `1.25e-6 / 1.58e-6`. The reference shape and recipes are separate from the Automatic trials; both calculational paths use GHOST's boundary formulation.

Automatic chose its P1 fallback for this case. At Standard, L0 → L2 → L4 produced worst errors `5.32e-4 → 3.79e-4 → 2.72e-4` and panel counts `529 → 563 → 579`. The gate passed in both polarizations at each layer count. Applying Claude's exact six `1e-4` limits instead correctly refused all three. The retained intermediate fields of a refusal are diagnostics. They were never published by Automatic.

We also ran the exact small mixed 2.5 GHz L0/L12 controls. With L0 the six-limit `1e-4` policy passed a P1 pair with TE change `8.95e-5`. Against the external reference the TE error was `1.588e-4`, while TM was `6.67e-5`. With L12 **all 40 corner rays became finer**, yet the production gate rejected the condition estimate `1.53745e6` against its `1e6` limit. A geometric preflight alone cannot qualify the system.

## What a defensible guard can do

`preflight.py` runs the actual first Automatic mesh planner and exits before numerical assembly. For each protected vertex it measures the length of the first panel on every outgoing physical segment, then compares with the baseline on the identical shape. On the three 15 GHz fixtures it took 0.05–0.23 s per mesh after imports. The first P2 of L4 coarsened **20/22, 34/40 and 36/40** of these lengths relative to L0. L8 coarsened **8/22, 4/40 and 24/40**. A research screen that sends an input back to L0 if a majority of rays get coarser caught every measured L4 regression. It admitted the two more accurate L8 cases on the wedge and small-scale mixed body, rejected the beneficial scaled L8, and admitted the independent positive L4/P1 case. Requiring *every* ray to be at least as fine rejected all three beneficial 15 GHz L8 cases. This screen was constructed following the tracing. These counts are an in-sample test; field confirmation on new physical configurations is necessary.

**Decision.** Retain an ungraded branch in a future research search. Use preflight to avoid grading that degrades the existing true-corner resolution; protect opposing-face and wavelength sampling as established in the previous gap study. Require the usual numerical gate in every route, and independent h/p confirmation of a requested strict field target. A passing two-mesh comparison can have common discretization error. Without an external bound the true field could lie closer to either candidate. Independently verifying an extra candidate also consumes time and memory even if the search eventually returns L0. The current evidence supports an empirically guarded candidate, not simultaneous guarantees of no time, RAM or true-error regressions.

## Reproduction

Set `GHOST_ROOT` to a clean production checkout at `0ebf027` and `CPU` to an available logical CPU. Commands start in this folder. The source audit at `c20b1e9` is only needed to regenerate Claude’s inputs or reimport his references. The exact inputs and fields are already included here.

```bash
export GHOST_ROOT=/path/to/0ebf027 CPU=4
python import_claude.py /path/to/claude/audits/claude-2026-11-29/discretization-study
bash own_runs.sh
bash own_ref.sh
bash launch.sh
bash preflight.sh
bash intervened.sh
python score.py > summary.json
python guards.py > guards.json
```

Raw trial fields, per-step meshes where instrumented, wall time and RSS, accepted `.grim` files, rejected gates, reference fields, and exact coordinates accompany the report. `guards.py` verifies matching angle counts and strict replay of original coordinates, segment ordering and fields in the frozen controls. The guarded-redistribution jobs use per-subprocess memory/time caps. Windows and a physical 32 GB desktop remain untested.
