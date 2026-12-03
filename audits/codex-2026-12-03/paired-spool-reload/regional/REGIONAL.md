# Paired regional TM spool reload on two coated conductors

At 9 GiB, baseline `b78da1f` and release candidate `cee12da` both built the multi-region TE/TM operator pair, wrote the TM operator to disk, loaded it, and passed the discrete-system quality gate. They produced identical complex values at all 180 angles in both polarizations. The first TM admission in the patched process saw 151,912,448 bytes of RSS, down from 409,501,696 immediately before the reload. Both versions admitted exactly 7.840972 GiB of additional allocation at that point.

## Fixture and metric

The two eccentric, differently coated PEC cores have shell permittivities 2.8 − 0.06i and 4.2 − 0.09i, and unit relative permeability. The fixed P1 mesh has 2,784 panels and 4,416 unknowns per polarization in three regions. We used 10 GHz, 180 monostatic angles from 0° to 358°, and the public fresh survey entry with explicit Compressed, automatic storage and documented `compressed_far_method=verified_cur`. The driver observed `regional_coefficients.PairedOracle` during TE and `SpooledOperator.load` during TM. A fresh Dense solve on the identical mesh used the full far operator.

The original fixture and historical hierarchical field reference come from Claude commit `f1c13cb82366241738301a40340deb734b11ae00`, directory `audits/claude-2026-12-01/sparse-assembly`, files `inputs/two_shells.geo` and `results/time_shells_shipping_1.npz`. Geometry SHA-256 is `5ab9967b042193073a85fbd54ffadc3b5cae7cdbc721c24e2d2494764871a2ae`. Field errors are maximum complex angle differences divided by the reference channel peak. No continuum reference was used.

## First hosted runner

| Budget and path | Outcome | Wall seconds | Peak process-tree RSS, GiB |
|---|---|---:|---:|
| 9 GiB, Dense | Published | 10.45 | 1.075 |
| 9 GiB, stock Compressed | TM loaded and published | 22.86 | 0.905 |
| 9 GiB, patched Compressed | TM loaded and published | 23.13 | 0.914 |
| 1.453125 GiB, stock / patched | Both refused during TE construction at tile (5, 5) | 6.23 / 6.15 | 0.530 / 0.548 |
| 1.50 GiB, stock / patched | Both refused during TE construction at tile (14, 7) | 8.14 / 8.15 | 0.576 / 0.577 |
| 0.20 GiB, stock / patched | Both refused in preflight before either operator was built | 0.75 / 0.74 | 0.110 / 0.110 |

Every published Compressed field matched fresh Dense to 9.59e-13 TE and 6.87e-14 TM. Fresh Dense matched the historical hierarchical fields to 1.91e-11 TE and 3.76e-11 TM. Both references compare discrete solutions. The two measured Compressed runs had a single TM load, 257 admission checks each, and identical 312,016,896-byte spool payloads.

The stored operator was 312,582,656 bytes (0.291115 GiB), including 0.000527 GiB of metadata. The disk payload was 0.290588 GiB. The first admission requested the entire payload plus 16 MiB workspace, or 0.306213 GiB. Subtracting the funded initial allowance from the stable limit yielded a 1.159028 GiB charged resident amount on both revisions. Leaving one to two disk payloads after that charge takes a total budget of 1.449616 to 1.740204 GiB.

The two early TE refusals each imply a different constraint for the assembly phase. Only 104,888,448 and 155,220,096 bytes, respectively, were available to store tiles, a difference of 1.355440 GiB from either total budget. The observed full TE operator would require a total budget of at least 1.646555 GiB. The first pressure points therefore could not reach TM. The next test used 1.71875 GiB to exercise the interval in which these two constraints overlap.

## Targeted 1.71875 GiB budget

Both revisions built the TE pair, loaded TM and published under the new budget. The paired constructor received a 391,885,696-byte cap. Both TM loads made 257 admissions. At the first admission the modeled process/geometry term was 1,243,930,612 bytes (1.158501 GiB). The numeric payload already owned was 0.000527 GiB. The remaining stable allowance was 0.559722 GiB, equivalent to 1.926 disk payloads. The first request including workspace was 0.306213 GiB.

| Same hosted machine | Baseline | Release candidate |
|---|---:|---:|
| Wall time at 1.71875 GiB, s | 25.56 | 25.74 |
| Peak process-tree RSS at 1.71875 GiB, GiB | 1.011 | 0.897 |
| Before TM load, bytes RSS | 458,170,368 | 457,674,752 |
| At first TM admission, bytes RSS | 458,170,368 | 151,937,024 |
| Worst TE / TM error against fresh Dense | 9.59e-13 / 1.10e-13 | 9.59e-13 / 1.10e-13 |
| Worst TE / TM error against 9 GiB Compressed | 0 / 1.16e-13 | 0 / 1.16e-13 |

The reference jobs on this host took 10.03 s for Dense and 22.88 s for 9 GiB Compressed. The geometry estimate set the admission allowance while memory release lowered RSS. The patch recovered no additional budget point on this multi-region fixture. The original homogeneous-pentagon false refusal concerns a different balance between the modeled overhead and observed memory.

A fresh repetition of the 1.71875 GiB pair compared the two complex arrays directly. All 180 TE and 180 TM samples had zero numerical difference. Stock took 26.20 s and peaked at 0.976 GiB, while the candidate took 25.42 s and peaked at 0.912 GiB. Both matched pairs used less peak RSS on the candidate. Their elapsed-time differences had opposite signs.

## Reproduction

Use `run.py` and `solve.py` from this directory, plus checkouts of the baseline, candidate and pinned Claude revision. Each call to `run.py` requires a new output directory. It launches a fresh process for each attempt, records charged wall time and samples the entire process tree every 80 ms. The wrappers call the original solver and memory gates; they do not run garbage collection or trim the heap themselves.

```sh
python run.py baseline candidate claude first-results
python run.py baseline candidate claude gap-results --gap-only
python run.py baseline candidate claude repeated-pair --compare-gap
```

- First runner https://github.com/14cole/20261028_GRIM/actions/runs/47052654946
- Targeted runner https://github.com/14cole/20261028_GRIM/actions/runs/47053238355
- Direct same-budget field comparison https://github.com/14cole/20261028_GRIM/actions/runs/47053733509
