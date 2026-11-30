# Does the input encoding change a strict Automatic decision?

On this six-edge asymmetric PEC body, the same physical contour could be accepted or refused depending on where collinear primitives were written. At 15 GHz the original geometry at P1 passed the full six-limit `1e-4` policy with a measured complex change of `8.01e-5` and TE error `9.44e-5`. Four dyadic layers produced a *more accurate* field, about `5.03e-5` TE versus the independent reference, as measured in its identical Standard pair. The strict job refused that pair, including a measured complex change `1.01088e-4` and RMS phase change `0.02127°` against `0.02°`. Eight layers passed at `1.16e-5` TE. A gate refusal cannot by itself identify a less accurate mesh. All fields used for these comparisons passed their originating policy.

The 84 mm asymmetric polygon was submitted with 6, 48 collinear, or recursively split primitives at both ends of each physical side. `run_case.py` preserves such vertices and uses the shipping Automatic entry with all six policy limits. Shipping Standard uses a 5% maximum complex change. The strict policies use `1e-3` or `1e-4`, with RMS complex change set to half that value, and all four dB/phase limits scaled consistently with Claude’s function. The requested refinement factor remained at 1.5. `references/` contains the full independent uniform P3 fields, input files and timing metadata from the preceding audit `f46096f` (`segmentation/`). At 4 GHz the two reference meshes were 40 and 64 subdivisions per original primitive, at 15 GHz 80 and 144. Their worst TE changes were `1.99e-6` and `2.03e-6` of peak. Both polarization arrays contain 180 distinct physical monostatic directions; the scoring script checks that their angle axes match.

We ran 30 encoding jobs and 28 fixed-encoding input-density cases. Across both suites, 21 of 24 `1e-3` jobs and seven of 24 `1e-4` jobs returned; ten of ten Standard jobs returned. All published fields in this particular experiment were inside the respective maximum field threshold. Gating the available first-order error estimate as an additional limit would have declined ten genuinely in-target jobs. Other independent studies in this archive find false acceptances, including cases where that estimate would also pass. Choosing a policy on a single geometry would miss both behaviors.

The density sweep includes repeated identical settings between the two suites (in particular the nominal 20 PPW and N=0 baseline); these counts describe job attempts. Fresh-process host times, sampled RSS, numerical metadata, rejection strings and raw fields are archived for every applicable job. Reproduce in a fresh evidence copy. Remove or relocate existing run data first because `run.py` skips measured settings.

```bash
python run.py "$CHECKOUT" --cpu 3
python run.py "$CHECKOUT" --cpu 3 --density-sweep
python score.py > summary.json
```
