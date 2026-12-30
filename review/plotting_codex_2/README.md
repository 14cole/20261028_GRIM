# GRIM Plotting investigation, round 2

Investigated [86a88420](https://github.com/14cole/20261028_GRIM/commit/86a884201a89e25cbbef3b55376a9099884b41f6). All work here is review material. The program and its guide are unchanged. Each issue comment names its own reproducible script commit. Commands assume a repository checkout with the review branch files present.

## What to check before using a gap level

1. Keep a native master. Verify time sign, range phase, V direction, phase center and registration before complex arithmetic. In [one Offset example](t8/time_sign.png), a correct peak gain hid a mirrored location.
2. Define what the gap level means. To ask how adding a gap changes the panel, compare the complex fields of two otherwise matched panels. Check [how much displacement is tolerable](t12/drift.png) before interpreting that difference.
3. For a single run, check which other scatterers share the mask and whether delayed energy extends beyond it. The [distance and margin map](t1/map.png) applies to the stated synthetic line. No fit residual establishes feature isolation.
4. Inspect the acquired samples per look. When blocks have different steps, a false peak may lie inside the plotted area. Verify it against the unambiguous interval of every contributing block. Use new measurements to test possible aliases.
5. Preserve the signed original dB differences by angle and frequency. Report coverage within ±3 dB, the fraction at least 5 dB off, and unknown coverage. A fitted angle shift needs independent justification. Report it separately.

## Evidence by topic

| Topic | Engineering question | Published findings |
|---|---|---|
| [T1](t1/) | [When can Mask Cut recover a line within 3 dB?](t1/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203141941) |
| [T2](t2/) | [How does a GHOST line compare with a finite 3-D panel?](t2/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203302114) |
| [T3](t3/) | [How can a comparison preserve local misses?](t3/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203176833) |
| [T4](t4/) | [How fine should sweeps be, and how certain are the statistics?](t4/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203235009) |
| [T5](t5/) | [How much measurement error can a good image hide?](t5/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203274124) |
| [T6](t6/) | [What agrees with independent measurements and a second image former?](t6/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203351165) |
| [T7](t7/) | [What changed since P1–P15, and what breaks on joined grids?](t7/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203352320) |
| [T8](t8/) | [Which data routes preserve the physics?](t8/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203517283) |
| [T9](t9/) | [Which reconstructions help with incomplete sweeps?](t9/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203494632) |
| [T10](t10/) | [How long do complete window actions take?](t10/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203656282) |
| [T11](t11/) | [Do plots stay current during long sessions?](t11/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8206028333) |
| [T12](t12/) | [Which four additional checks would help most?](t12/report.md) | [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203411765) |

## Reproduce

From repository root on Linux with Python 3.12 and the pinned dependencies, use

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export QT_QPA_PLATFORM=offscreen PYTHONPATH="$PWD:$PWD/tools/GHOST"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd GRIM_Backend/tests && ../../.venv/bin/python -m unittest test_mask_cut)
```

The 21 Mask Cut tests passed on this checkout. Each topic report gives its own command. Reruns replace generated review results locally. Timings, temporary memory use and small numerical differences can depend on the host. T6 downloads its public sources outside the checkout. T7 needs the first review commit in the local Git object store. T10 and T11 are separate offscreen application exercises. For timings, avoid running additional benchmarks at the same time.

## Interpreting the numbers

Where applicable the base quantity is complex field amplitude. Level difference in dB is 20 log10 of the magnitude ratio, equivalently 10 log10 of the power ratio. A coherent image pixel, an angular mean of power, and the change produced by cutting an opening answer different questions. Differences and counts refer to the stated cases, scoring regions and thresholds. No fleet prevalence or statistical independence of adjacent samples is assumed.

All inputs are synthetic except the public comparisons in T6. T2's compact resistive sheet is a numerical benchmark. It cannot set an X-band tolerance for an unspecified real gap. Consult the limitations in each report before applying the results to a different geometry.

