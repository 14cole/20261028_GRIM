# The P1 fix is on main; the 4.4 GHz twin responds to local mesh grading

Pull request 9 was merged into `main` as `cfd8b3fd6e89789a05a7672292d9acb982bc5739`. The merge tree is identical to its reviewed head `592025457cbd45260dc0e5dd89000a84c8c70a8e`. The only files changed since `0ebf027` are the P1 near-panel integrator and its regression. We checked the PR head and reran its three tests with all 18 native and fallback subcases before merging. GitHub listed no automated check runs on that head. [PR 9](https://github.com/14cole/20261028_GRIM/pull/9)

**The previously successful 4.0 GHz geometry partition also works at 4.4 GHz. A preprocessor reproduced it from the two PEC outlines without calling the solver.** The evidence supports resolving a small region around each facing tip. It does not support a new field-accuracy setting or a general speedup. This research branch adds only audit material to the merged main tree. Its numerical comparisons separately call the shipping code and the earlier research controller at `22f04f5`.

## What was independently confirmed

We checked Claude’s report and all 48 decisions at `2aace482116d7eebab0a6c8abaa34e41aeb01ee9` and rescored all seven returned fields in both polarizations. There were 41 refusals, four in-target publications and three out-of-target publications; the last count includes two gate settings returning the same P3 field. Shipping P1 refused all twelve custom-policy inputs. At 4.4 GHz/20 PPW, the P2/P3 change was `7.773e-4` and the published TE field error was `1.273e-3` against a `1e-3` target. Fine P2 after h-refinement also missed the target. Claude’s independently refined GHOST reference agreed with the previous Nyström result within `8.20e-7` of peak. The two enriched publication rules remain closed as supported field-accuracy policies.

The measured error/change ratio was about 1.64. Its reciprocal, about 0.61, is a fitted multiplier for that ratio. To refuse this exact input on maximum change, any threshold below `0.7773t` would suffice; `0.8t` passed. Neither calculation bounds the field error on another geometry. Details and per-angle inputs are in `claude-review/REPORT.md`.

## Geometry-only identification

The prototype reads closed disjoint PEC polygons, reconstructs their physical straight sides, looks for opposed outward normals and overlapping faces, and projects visible tips into the interior of the opposite side. For this research trial we specified a 1 mm gap limit, up to 5° from parallel, no obstruction across the overlapping corridor, 12 regular intervals per free-space wavelength and six nested end layers. These are input parameters for a test, not material or resonance thresholds. The emitted file retains the physical boundary and explicitly specifies the new partition.

At 4.4 GHz it found the **35 mm overlap across the 0.30 mm gap** and both projected tips from the literal eight-edge file. In the regular control mesh a knot already happened to land at each projected point. Designating them as centers of local refinement changed the spacing *around* those points. Moving both centers 1.2 mm along the faces also worked on this particular frequency. Exact coincidence at the tip was not required here.

An independently registered set of five geometry controls checked every emitted subedge against the original contour. Rotation, translation, input reordering, winding reversal and redundant collinear splits preserved the physical result. With a blocker occupying only the middle of the corridor, the conservative visibility check omitted two individually visible tip projections. It found the four nearer projections and emitted no unexpected ones. Thus the current implementation can abstain on useful refinements. It is a research tool for disjoint PEC outlines; graded mesh detection for coated, touching and general multi-material geometry has not been validated. See `detector/REPORT.md` and `geometry-check/REPORT.md`.

## Solving the 4.4 GHz counterexample

We used 180 distinct monostatic angles and compared the raw complex amplitudes separately for TE and TM. The independent Nyström and Galerkin reference families are the ones that resolved the original false publication. Including the two earlier refinement levels, their largest pairwise discrepancy was `2.28e-6` of peak. The following comparisons used identical physical boundaries.

| At 4.4 GHz | Realized panels per order | P2/P3 result at six-limit `1e-4` | TE discrepancy of P3 vs finest Nyström |
|---|---:|---|---:|
| Original 20 PPW input | 146 | Refused; at `1e-3` it falsely published | `1.27347e-3` at the looser setting |
| Literal mesh previously tested at 4.0 GHz | 260 | Published | `1.46e-7` |
| Automatically detected facing-tip zones, generated at 4.4 GHz | 270 | Published, change `8.46e-6` | `1.22e-7` |
| Uniform comparison, matched to exactly 270 realized panels | 270 | Refused, change `2.70e-4` | `4.62e-5` in an independent specified-P3 solve |
| Same local rule with refinement centers shifted 1.2 mm | 269 | Published | `2.06e-6` |

On the automatically detected mesh the TM comparison was `6.46e-9`. The finest-reference discrepancies on that mesh are below the reference spread, so we claim resolution **comfortably inside `1e-4`**, not true `1e-7` accuracy. The uniform mesh at the same budget already had an in-target P3 field in a separate specified-mesh calculation, even though the order check refused to publish. With shipping’s extra mesh grading disabled in a fixed-order diagnostic, comparing 190 panels on each mesh gave TE discrepancies `5.92e-4` uniform and `9.12e-6` locally refined. At matched count, point placement affected field quality. Nominal input intervals and realized solver panels are recorded separately.

On the original-input, `1e-3` research job, three fresh repetitions gave medians of 1.61 s / 113 MiB for the original mesh and 2.77 s / 145 MiB with the detected zones. Generation took around 3.3 ms, included in the latter clock. The higher cost bought an accurate field in place of an incorrect one. No speedup was observed here. `solver/REPORT.md` gives the controls and their qualification status, per-run resource measurements and both polarization arrays.

## What a user gets on current main

The shipping presets have no automatic facing-tip preprocessor. Supplying the generated `.geo` to current main at 4.4 GHz let **both Standard and Tight** return the same 368-panel P1 result; each refused the original input. Independently measured error was **0.08237% TE and 0.000292% TM**, above a hypothetical 0.01% target in TE. The named presets assess mesh-to-mesh change under their existing limits. At 4.0 GHz the named presets still refused even on the generated input. The fine P3 field results above concern a different solve. See `shipping/REPORT.md`.

**Decision.** Ship the P1 repair. Keep both enriched precision policies research-only and the shipping defaults as they stand. Facing-tip grading is a useful geometry lead for this class of gap, with a known cost and conservative misses. Passing the real mesh comparisons remains insufficient to certify a field-error bound. All measurements used one Linux host. Windows and a physical 32 GB desktop were untested.
