# Cross-method agreement misses the same slot response in two independent solvers

**Use disagreement as a warning. Agreement between shipping Galerkin and Claude's exact (6,6) Nyström cannot certify a 0.1% field target.** On an actual field returned by shipping Automatic, the worst disagreement over both polarizations and all 180 monostatic angles was **0.05616%**. The two TE fields were **0.24658%** and **0.29856%** away from the independently refined reference.

## Literal input and calculation

Two separate perfectly conducting rectangular solids in air at 4.15 GHz, measured in metres. The first extends from x = −0.06000 to −0.00015 and y = −0.0200 to +0.0200. The second extends from x = +0.00005 to +0.04990 and y = −0.0155 to +0.0245. The clearance is 0.20 mm and the opposing faces overlap over 35.5 mm. No material, angle, amplitude convention, or physical contour was changed between the two methods. The angles run 0°, 2°, …, 358°. The formulas below operate on the complex fields, without fitting a phase or normalization.

For each polarization, define candidate error E(X) = max over angle |X − R| / max over angle |R|. For a proposed cross-method check without a reference, use D = max over angle |G − N| / min(max |G|, max |N|). This is the more conservative of dividing by the Galerkin peak or the Nyström peak. Both polarizations must pass the target for the check to accept. The results below are percentages. G is the published GHOST field, N uses Claude's unchanged half-wavelength initial panel rule, order 6, depth 6, 32-node near integration, TM combined field and TE fitted extinction rows. The native input density varies, leaving the physical geometry identical.

| GHOST solve | TE pair difference | TM pair difference | GHOST TE error | Nyström TE error | GHOST / Nyström TM errors |
|---|---:|---:|---:|---:|---:|
| Stock Automatic, Standard, 95 input PPW | **0.0561595%** | 0.0002546% | **0.246577%** | **0.298557%** | 0.000233% / 0.000485% |
| Fixed P3, 68 input PPW, native quality gate | **0.0102971%** | 0.0022508% | **0.306969%** | **0.298557%** | 0.002718% / 0.000485% |

At 95 PPW the ratios E(G)/D and E(N)/D are **4.39 and 5.32** in TE. At fixed P3/68 they are **29.81 and 28.99**. G and N both attain their peak TE error at 304° for both comparisons. The normalized absolute complex inner product between their angular TE error vectors is 0.99988 for Automatic and 0.99949 for specified P3. These observations show how the two inaccurate angular patterns subtract away. The fitted extinction residual in the Nyström solve was 8.16e−5. The finely resolved physical-trace solver found a maximum facing-surface TE field about 59 times the incident amplitude.

Automatic returned a mesh-checked 818-panel P1 solution at 95 PPW (3.78 s / 143 MiB). Its **actual** baseline Standard policy sets 5% maximum and 2% RMS complex *change*, along with magnitude and phase limits. Its own Standard result makes no claim to 0.1% field accuracy. With the research 0.1% six-limit policy the same density **refused**: maximum complex change 0.422841% against 0.1%, RMS 0.202138% against 0.05%, plus phase and dB violations. At 20 PPW Standard refused. At 68 PPW Standard published (0.65923% TE error); the stricter research policy refused. At 90 and 92 PPW Standard also published and the output passed the proposed 0.1% cross-check while both methods were outside it. Thus the witness survives changing the input density.

The specified-Galerkin comparison used 360 P3 panels, native condition estimate 550,129, accepted residual/condition quality gates, with one fresh process taking 6.70 s / 178 MiB. This output was never represented as mesh-certified. The Nyström candidate used 672 boundary unknowns and took 7.57 s / 107 MiB. Native and Nyström were fresh single-threaded processes under concurrent container load; comparison of these individual times is unnecessary for the acceptance result. A release-core replay gave specified fields identical to baseline and Standard/95 fields within 4.9e−14 of peak. The replay checkout was cfd8b3f; its active numerical core matches 394f782, whose subsequent changed GHOST files were two documents and GUI solver text.

## Reference uncertainty and selection

For R we used GHOST P3 on a different tip-aligned, corner-refined mesh, 392 panels. A 278-panel P3 reference, a 424-panel P2 reference and a separately assembled 1,778-unknown physical-trace Nyström reference all use the same physical polygon edges. The physical-trace solver uses different equations from the production variational method, performs its own close integration, and radiates the retained physical traces directly. Both reference methods resolve the projections of the opposing conductor tips on the slot faces. Its two-channel disagreement with the fine P3 reference is 8.36e−7 TE, 8.75e−9 TM. The **largest** spread among all retained comparisons to R is 9.21e−6 TE / 6.56e−8 TM as fractions of peak (0.000921% / 0.00000656%). This is empirical reference uncertainty. Every independent refinement gives the same pass/fail decision with wide margin.

The 1%, 0.1% and 0.01% thresholds, both-channel metric and two-method reference requirement were chosen before scanning. This was an adversarial search. After discovering that a shifted 0.20 mm slot produced errors with matching sign, I bracketed the Galerkin density to expose and verify false agreements, and ran the actual shipping controller. The stronger 68 PPW ratio was located through that scan. The observations demonstrate existence; frequencies of false publications over ordinary user geometries cannot be inferred.

A separate initial scan over ten earlier gap cases plus a 60 µm/15 GHz case recorded 3,731 combinations of available solver fields, not 3,731 independent solves. It also gave a 1% counterexample on the original 0.30 mm twin at 4 GHz: specified P1/40 PPW and shallower Nyström (6,1) differ by 0.4218% TE but have 6.991% and 7.340% TE errors. Shipping Standard correctly refused at 20 and 40 PPW. No claim about Claude's depth-6 setting relies on this shallower example. No claim that the native 0.1% certification on this shifted slot failed is supported; the actual research-policy jobs cited above refused. No evidence here supports a new universal safety multiplier.

## Reproduce

Use Claude commit 0914b0a, preserving its audit paths, and GHOST numerical code at 0ebf027. Use a Linux Python 3.12 environment with project dependencies. The standalone scoring steps below only need NumPy and the packaged raw arrays. For the 60 µm supplemental screen, the slot results from the sibling review can be regenerated with its separate instructions.

```sh
python witness.py
python exact_witness.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GRIM_ROOT=/absolute/path/to/0ebf027
export SURVEY=/absolute/path/to/claude/audits/claude-2026-11-30/methods-survey
out=offset/slot-0.5-0.2-4.15
python solve.py n slot-0.5 .2 4.15 6 6 "$out/n"
python solve.py s slot-0.5 .2 4.15 95 0 "$out/s-95-standard" --shipping-standard
python solve.py s slot-0.5 .2 4.15 95 0 "$out/s-95-strict" --target .001
python solve.py g slot-0.5 .2 4.15 3 68 "$out/g-3-68"
python slot_ref.py .2 -.5 4.15 18 9 3 "$out/ref"
python slot_ref.py .2 -.5 4.15 28 12 3 "$out/ref-p3-28"
python slot_ref.py .2 -.5 4.15 34 12 2 "$out/ref-p2-34"
python trace_ref.py slot-0.5 .2 4.15 6 11 7 48 "$out/ref-trace"
python exact_witness.py
```

The `prior/` directory retains all four reference fields per earlier case, their provenance within the Codex 22f04f5 research archive, and the prior candidate fields. `results/` records the initial scan's literal inputs, complex fields, timed jobs and refusals. `offset/` records the new geometry and every claimed reference. The shipping code and Claude solver were used unchanged. Windows and a physical 32 GB desktop were not tested.
