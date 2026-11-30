# Automatic certification on a gap, coating and material junction

**Yes. At the shipping 1.5 refinement factor, Automatic can pass all six specified mesh-change tests yet return a field outside either `1e-3` or `1e-4`.** At 3 GHz a 240 µm gap missed `1e-3` by 3.36×. A partially coated PEC junction missed `1e-4` by 1.26×. Both failures occurred on the small-job P1 path, with 180 distinct monostatic angles, both physical polarizations, and the normal production quality gates. An uninstrumented rerun exported bit-identical fields for both.

## What we compared

We used GHOST `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. The shapes were independently designed for the preceding audit at `f46096f`. They are two adjacent irregular PEC polygons, a PEC polygon carrying an explicit 25 µm dielectric coating, and a partially coated PEC with two three-way material junctions. The material has relative permittivity `2.8−0.08i` and permeability `1.05−0.015i`. The geometric boundaries consist of their original straight edges throughout. A mesh parameter changes the number of panels per wavelength on those edges. The incident angles are 0 through 358° in 2° increments. Exact unit-metre inputs and per-study registrations accompany this report.

For each channel the field error is `max |A−R| / max |R|` over all angles. The reference fields were produced outside the Automatic search on the same physical geometry with separate P2/P3 discretizations. The primary registered 3 GHz reference was P3 with 80 requested panels per original edge (`s80`). The alternative references were P3 at 48 and P2 at 48 (junction) or 80 (gap and shell). At 15 GHz the primary gap reference had 112 panels per edge. These are independently discretized numerical comparisons using the same physical equations and solver. Post-discovery P3 refinements at 92 panels per original junction edge and 112 per shell edge confirmed the examples. A junction P3 attempt at 112 was rejected by the `1e6` condition gate (estimated `1.254e6`), and supplied no reference field.

Our initial run tightened max/RMS complex limits to `t`/`t/2` while leaving the shipping Tight dB and phase limits. All key cases were rerun with the **full six limits**, namely RMS/max complex `t/2`, `t`, RMS/max dB `20t`, `100t`, and RMS/max phase `200t`, `1000t` degrees. The dB and phase floors both remained `0.03`. The `1e-4` policy matches Claude's follow-up policy, and all six dimensional limits scale by ten at `1e-3`. Stock Standard and Tight were included as controls. They target maximum complex mesh changes of 5% and 1%, respectively.

## Default-factor evidence

Every row in the table passed all six full policy limits. The published result uses P1. The change and estimate are the actual worst-channel values in the exported convergence metadata. The range is the TE field discrepancy across all available independent references. Every TM result was inside policy. In the preceding independent fixed-mesh study, moving one existing knot on each facing edge substantially changed the accuracy of TE. More points or a smaller measured change did not consistently favor accuracy in the current density scan.

| Geometry and PPW | Target | Base→fine panels | Reported change | Reported fine-error estimate | TE field error range | TM field error vs primary |
|---|---:|---:|---:|---:|---:|---:|
| Gap, 18 | `1e-3` | 116→154 | 6.370e-4 | 1.944e-3 | 3.354e-3–3.356e-3 | 1.055e-4 |
| Gap, 28 | `1e-3` | 157→222 | 8.147e-4 | 1.968e-3 | 1.482e-3–1.485e-3 | 4.124e-5 |
| Partial coating, 22 | `1e-4` | 142→198 | 9.287e-5 | 2.355e-4 | 1.202e-4–1.271e-4 | 3.717e-5 |
| Partial coating, 23 | `1e-4` | 146→204 | 9.991e-5 | 2.515e-4 | 1.108e-4–1.177e-4 | 3.531e-5 |
| Thin shell, 16 | `1e-3` | 165→235 | 9.998e-4 | 2.357e-3 | 1.200e-3–1.244e-3 | 1.741e-4 |
| Thin shell, 17 | `1e-3` | 171→243 | 9.329e-4 | 2.216e-3 | 1.141e-3–1.186e-3 | 1.630e-4 |
| Thin shell, 18 | `1e-3` | 182→259 | 8.490e-4 | 2.007e-3 | 1.024e-3–1.069e-3 | 1.386e-4 |

The 18 PPW shell is a borderline case. Every reference puts it outside, but the smallest excess is smaller than the observed reference spread. The other six rows exceed the target even after allowing for the cross-reference drift. The new P3 `s80→s92` change at the junction was `6.69e-7` TE / `3.26e-7` TM. Relative to `s80`, the maximum earlier reference changes in TE were `4.52e-6` for the gap, `6.27e-6` for the junction and `3.68e-5` for the shell.

The native 20 PPW / `N=0` control illustrates why a single successful test can miss this problem. At 3 GHz the `1e-3` gap was refused, the junction passed within target and the shell passed with `9.14e-4` TE error vs primary. All three `1e-4` requests were refused. The 15 GHz gap at `1e-3` was refused even though its retained trial field agreed with all three references within target. The predeclared frequency scan at native density found no new accepted miss. Only the closest accepted case (3.2 GHz shell) received three independent checks. The other accepted off-frequency shell runs were screened against one P3 reference, and the four strict junction requests were refused.

At the separately tested, legal refinement factor **1.1**, the native 20 PPW gap passed `1e-3` with a change of `3.823e-4` and a TE error of `4.477e-3–4.480e-3`. The junction passed `1e-4` with a change of `4.661e-5` and a TE error over `2.12e-4`. The thin shell also missed `1e-3`. In each case the P1 mesh pair was too similar for its difference alone to reflect the published fine field's error.

## Which P1 check helps?

- **Gate the existing estimate.** Comparing the displayed first-order Richardson estimate against the requested maximum would reject every P1 row in the table. It would also reject accurate native-density results, such as the shell at `1e-3`. For the 18 PPW gap the estimate itself is lower than the measured field error. Use it as an escalation trigger.
- **A same-fine-mesh P2 comparator can also miss.** We applied shipping `evaluate_mesh_convergence` to the actual P1 and P2 fine fields. Both channels passed all six numerical metrics on the junction at 23 PPW and the shell at 16, 17 and 18 PPW. For the junction the P1→P2 complex change was `9.26e-5`, yet P1 had `1.17e-4` error vs primary. For the shell at 16 PPW the corresponding values were `9.67e-4` and `1.23e-3`. The TE comparison correctly refused the gap at both densities and the 22 PPW junction.
- **Qualify and publish the P2 fine solution.** The separate P2 h-refinement pair passed all six gates on all seven challenge settings. Both fields agreed with every independent reference within 0.285 times each requested budget. Against primary P3, the largest errors were `2.84e-4` at the `1e-3` target and `2.63e-5` at the `1e-4` target. These tests measure the additional work as a new fresh solve of the entire P2 pair. The per-case wall and RSS are in `guards.json`. The trials took 4–10 s on a shared Linux host with the small fixtures. They do not establish an implementation-wide speed benefit.

**Decision.** A supported precise workflow for small jobs should escalate weak P1 evidence and publish a qualified higher-order solution when available. A simple P1↔P2 acceptance threshold at the full target can still pass an outside-budget P1 field. Validate any proposed policy across both independent polarizations and with a denominator and error budget that account for the comparison solution's own residual error. The seven favorable P2 results constitute empirical coverage.

## Reproduce

Set `CHECKOUT` to the production commit above. Use a scratch copy with the `results/` directory moved aside for a fresh run. The solver deliberately reserves each new run directory. Set `CPU` to an available logical CPU if 2 is unavailable. The original solves used one numerical thread, shipped Linux kernels and fresh Python processes. The recorded elapsed time starts before loading geometry and ends after validating the exported field or recording a rejection. It excludes Python imports. Peak RSS includes imports. No Windows or physical 32 GB desktop was tested.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python generate.py
# Bundled references are ready to use. To recompute the original 3 and 15 GHz families:
python reference_files.py "$CHECKOUT"
bash suite.sh "$CHECKOUT"
bash confirmations.sh "$CHECKOUT"
bash scan.sh "$CHECKOUT"
bash six_limits.sh "$CHECKOUT"
bash boundaries.sh "$CHECKOUT"
bash direct_checks.sh "$CHECKOUT"
bash confirmed_p2.sh "$CHECKOUT"
python fine_reference.py "$CHECKOUT"
python analyze.py > summary.json
python guards.py > guards.json
python score_six_p.py "$CHECKOUT" > p_confirmation.json
python verify.py
```

There are 108 certification records and 61 successful public `.grim` exports, including control policies, reruns and P2 alternatives. All successful exports were verified against the native complex arrays. The six direct runs used the untouched convergence routine and reproduced the observed-run fields bit for bit. A failed run's `.npz` contains only the attempted comparison arrays. Inspection from raw arrays is possible without rerunning the numerical solves.
