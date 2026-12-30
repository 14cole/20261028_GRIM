# UPD-246: exact sweeps with regular holes, joined sweeps with missing samples, time signs

Plotting session, commit `d930e9d7`, on top of `main` with UPD-239. Reviewed on 2026-12-30. The faults came from the [sixth review](../../cross_review/results/sixth_round/README.md) and [Codex's second round](../../cross_review/results/codex_second_round/README.md).

**Result: right.** One older fault next to it is confirmed and passed on: Overlap with the coherent mean combines files with opposite time signs (below).

## An exact sweep with regular holes is no longer taken for a rounded one

GRIM now looks at the whole axis in the file, not only at the selected part, and leaves a sweep alone if the holes are the multiples of a number.

- One target, 8 to 12 GHz in 10 MHz steps without the multiples of 100 MHz ([`f1_regular_missing.py`](../../cross_review/results/sixth_round/scripts/f1_regular_missing.py)): its level at 6 m goes from -2.46 to -0.01 dB, and the strongest false return in Azimuth vs. Downrange from -5.9 to -45.9 dB.
- [`regular_holes.py`](../../cross_review/results/sixth_round/scripts/regular_holes.py), a new seed, 60 exact sweeps each with every 3rd to 9th, 10th to 14th, 15th to 24th and 25th to 60th sample missing: 57, 60, 60 and 60 were moved before, now 21, 9, 9 and 6. What is left has its holes at other places than the multiples. Rounded sweeps are recognized as before.
- [`selections.py`](selections.py), 6,000 random selections from exact and rounded files: exact ones moved 1,010 before, 111 now; rounded ones left as stored or made worse 169 before, 54 now. In single precision (5,000) 788 before and 77 now, 173 before and 66 now.
- Codex's sweeps joined of parts with holes, a new seed: nearly all wrong before, now none of 3,172.
- UPD-234's `rounding_line.py` and `shown_places.py` with new seeds: no wrong line on rounding, and the images and the area shown stay as they were.

## Joined sweeps with a few samples missing

[`joined_parts.py`](joined_parts.py), random files of two or three parts with different steps, some samples missing at random. Files in which more than 2% of the looks get a wrong step or a wrong weight:

| Parts | Missing | `main`: step, weight | Now: step, weight |
|---|---|---|---|
| One after the other | 0.2 to 5% | 143, 146 of 173 | 0, 0 of 143 |
| One after the other | 10% | 44, 49 of 53 | 1, 2 of 44 |
| One after the other | blocks and 1% | 27, 29 of 37 | 1, 0 of 24 |
| In the same sector | 1% | 52, 57 of 57 | 0, 1 of 49 |
| In the same sector | 5% | 57, 61 of 61 | 2, 3 of 44 |
| In the same sector | 10% | 52, 54 of 55 | 5, 7 of 44 |
| In the same sector | blocks and 1% | 57, 64 of 65 | 7, 2 of 53 |
| Either | nothing | 0, 0 | 0, 0 |

Codex's case (3% missing) shows its strongest false copy at -32.5 dB instead of -18.6 dB; an equal share for each look gives -34.3 dB. For 7,200 looks by 2,001 frequencies the steps and weights together take 0.9 s instead of 0.4 s and 48 MB more ([`joined_time.py`](joined_time.py)).

## Time signs and range laws

- A file whose text holds "unspecified", "unknown" or "arbitrary" beside the time sign: Coherent - combined four of six such pairs with opposite signs before, now all are refused with the usual message.
- [`kept_signs.py`](kept_signs.py), 23 operations on files that declare the sign and the range law in only one of three places: `main` loses one or both in five of them (phase shift, offset, time gate, moving the phase center, Overlap), now all are kept.

## The memory limit of a Composite

`main` plans the size of the image with 2 GiB, whatever limit is chosen in the window. The new test fails there and passes with the update.

## Passed on: Overlap with the coherent mean and opposite time signs

[`opposite_signs.py`](opposite_signs.py): Coherent +, - and / refuse two files with opposite time signs, wherever the sign stands. Overlap with the coherent mean combines them, with only a note in the history: a constant target of 0 dBsm then reads between -40 and 0 dBsm. It is the same in `main`; the Plotting session saw it first. The remedy is the check that Coherent + already makes.

## Other checks

- The new tests fail on `main`. Odd selections (a single look, two looks, one frequency, falling axes, samples of zero) give the same answers as before.
- Windows: see [UPD-247](../UPD-247/README.md).

## What stays

- Exact sweeps with regular holes that aren't the multiples of a number, and exact sweeps of about 30 or fewer looks with four or more missing, can still be taken for rounded ones.
- A sweep selected whole from a file that was joined of two rounded sweeps stays as stored in 17 of the 6,000 selections (0 before).
- With a tenth of the band coarser than the rest and 8% of the samples missing, a fifth of the sweeps still get wrong weights (measured by the session).
- One to three single frequencies missing from a short sweep still show high false returns in Azimuth vs. Downrange, as a plain weighted sum does.

## Start

    python -W ignore selections.py CHECKOUT SEED COUNT [single]
    python -W ignore joined_parts.py CHECKOUT SEED SECONDS
    python -W ignore joined_time.py CHECKOUT LOOKS FREQUENCIES
    python -W ignore opposite_signs.py CHECKOUT
    python -W ignore kept_signs.py CHECKOUT
