# UPD-247: Assembly, five faults from the reviews

Assembly session, commits `e06ff18d` and `4444529c`, on top of `main` with UPD-243. Reviewed on 2026-12-30. The faults came from the [sixth review](../../cross_review/results/sixth_round/README.md) and [Codex's second round](../../cross_review/results/codex_second_round/README.md).

**Result: right.** All five are corrected, and builds without one of them stay as they were.

| Fault | `main` | With this update |
|---|---|---|
| The two files of a joint around a round body change places once the profiles are stored with few decimals ([`rounded_pairs.py`](../../cross_review/results/sixth_round/scripts/rounded_pairs.py), 80 new pairs at each of seven roundings) | taken for the wrong file: 8 pairs at 0.001 in, 36 at 0.1 mm, 40 at 0.01 in and 40 at 1 mm; dozens of false gaps | 0 at every rounding, one gap in each pair |
| The same in the Assembly tab, `f6c_in_the_panel.py`, `f6b_swapped_files.py 3 12` | joint with the wrong sign in 4 of 4 vehicles, up to 6.2 dB; 11 of 12 pairs changed places | right in all, at most 0.0 dB off; 0 of 12 |
| A seam that ends where the rounded corner of a door begins is refused ([`door_corners.py`](../../cross_review/results/sixth_round/scripts/door_corners.py), seeds 5 and 6) | 1,800 of 2,447 and 1,795 of 2,418 refused | 10 of 1,306 and 6 of 1,226 |
| The same for a seam that ends just before the corner | 43 of 2,387 and 53 of 2,364 refused | 0 |
| A placement CSV edited by hand (a space after each comma, a last line with one space) | the build stops with `KeyError` or `ValueError` | builds |
| "Use in Assembly" for a body that is there already ([`same_body_again.py`](../../cross_review/results/codex_second_round/scripts/same_body_again.py)) | turn and looks are lost | both stay; for another file of the same name the question names both folders |
| A wide, shallow gap 0.1 to 5 mm before a flare, beside a deep one ([`gap_by_flare.py`](gap_by_flare.py), 2,400 bodies) | missed in 501 of 1,812 | 0 |

## Other checks

- [`gap_outlines.py`](../UPD-229/gap_outlines.py), two new seeds: 25 of 285 and 24 of 281 outlines read wrong before, now 0.
- [`overlaps_random.py`](../UPD-229/overlaps_random.py), two new seeds: real overlaps stay refused as before. The same tenth of a percent is missed (41 of 42,736 and 41 of 41,977), all very short. 50,000 segments take a third of a second in both.
- [`same_builds.py`](../UPD-167/same_builds.py): 228 random vehicles built by both versions from the same files. No number, warning or refusal differs.
- `UPD-186/vehicle_files.py random` with two new seeds: nothing lost in saving, opening and building. `UPD-229/in_window.py`: a shared stretch is told and refused as before, and the build goes on once it is removed.
- The new tests fail on `main`. `test_assembly_features` also passes on Python 3.13 (114 tests).
- Windows (Python 3.11.9), together with UPD-246 and 248: every test file and all 14 probes, and 3,881 random actions without an error. One check in `test_po_solver` failed once and passed when repeated: it asks for the place of a new line before Qt has laid it out. That is a matter of the test only, and older than these updates.
- Random use on Linux, ten minutes each: 10,818 actions on the Assembly tab and 5,370 on the Plotting tab without an error.

## What stays

- Short real overlaps at a door's rounded corner are no longer reported: 55 and 51 in the two runs, the longest 0.35 in. There a line that runs on along the other can't be told from one that leaves it smoothly.
- **A shallow gap that ends exactly in the corner of an outward flare** is still missed beside a deep one: 266 of 588, before 198. The deep one alone is right in all. Nothing false is found in either version. [A few lines](corner_of_a_flare.diff) find all of them in my trial, with the other checks of the gaps unchanged; passed on to the session.

## Start

    python -W ignore gap_by_flare.py CHECKOUT SEED COUNT
