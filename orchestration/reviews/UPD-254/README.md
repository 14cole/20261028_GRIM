# UPD-254: "Gap: correct slanted looks" corrects VV only, and works for filled gaps too

From the GHOST session, commits `d516bafc` (a study) and `5913c5d3` (the change), on top of UPD-252. Reviewed on 2026-12-30. The owner approved the change in that session.

**Result: right.** The check box on the page of a line part, until now "Bare metal: correct slanted looks", made HH much too weak: 7 dB at 45 degrees and 14 dB at 60 degrees in the middle, for empty gaps 10 and 17 dB. I had checked in [UPD-169](../UPD-169/README.md) that the box does what its formula says, not that the formula is right for HH back to the radar. It isn't.

## Why

A straight gap is solved in 2-D for looks square to it. For a look tilted by an angle along the gap:

- **Field across the gap (VV):** its return falls with the tilt, about as the 2-D return at the frequency times the cosine of the tilt. The box takes just that, and it is right for empty and filled gaps.
- **Field along the gap (HH):** the electric and the magnetic part of the gap's return change in different ways. On the cone in front of the gap both fall, which is what the old formula had. Straight back to the radar the part of the field across the skin adds to it: an empty gap returns 1 + sin² of the tilt times its square-on value, and one with a high permittivity about the same as square on. So leaving HH as it is, is much closer.

I derived this on my own and got the same as the study's text.

## Checked

**The exact solution that it is measured against** (a gap with ends in a metal plane, in `tools/GHOST/studies/slanted_looks`): I solved four gaps, 45 to 55 mm long, a second time in another way ([`slot_rwg.py`](slot_rwg.py), a full-wave solver of my own that is not part of GRIM). Up to 45 degrees the two are at most 1.2 dB apart, mostly 0.1 to 0.4 dB. At 60 degrees up to 4.5 dB, in looks 20 dB or more below the one square to the gap.

**Random gaps against that solution** ([`gaps_random.py`](gaps_random.py), 10 GHz, 60 to 120 mm long, empty, foam, resin, glass, absorber and others, up to 3 mm wide, as deep as a sixth of the wavelength in the filling at most). Share of the looks within 3 dB, each averaged over nine lengths, and the middle of the errors:

| Tilt | HH, box off, and now also on | HH, box on before | VV, box off | VV, box on |
| --- | --- | --- | --- | --- |
| 30 degrees | 100%, 0.7 dB | 45%, 3.1 dB | 94%, 2.4 dB | 100%, 0.5 dB |
| 45 degrees | 90%, 1.4 dB | 0%, 7.3 dB | 1%, 5.7 dB | 97%, 1.1 dB |
| 60 degrees | 71%, 2.0 dB | 0%, 13.9 dB | 0%, 11.6 dB | 74%, 1.8 dB |

(68 gaps, seed 2; the column "before" 28 gaps, seed 1.)

**In GRIM:**

- [`one_field_only.py`](one_field_only.py): 120 random lines with random 2-D files. With the box, the new version gives the old one without the box for HH plus the old one with the box for VV, to the last digits. Without the box nothing changes.
- 228 random vehicles built before and after ([`builds_compared.py`](builds_compared.py)): both versions refuse the same 127 with the same words. Of the others, the 58 without the box differ only in the words of the advice, and 32 of the 43 with it have another field, as they should.
- Vehicles saved by the version before, opened, dropped, and taken from a draft ([`box_in_window.py`](box_in_window.py)): settings, page and advice are right, and the field differs only where the box is checked. The box with mouse and keyboard, two lines, every theme, 60 random steps: no error.

Tests on `main` with this update and UPD-252 and 255: see [UPD-252](../UPD-252/README.md#checked). The new test of slanted gaps passes on Python 3.13 too.

## What stays more than 3 dB off

- **Empty gaps in HH** read 3.6 dB too weak at 45 degrees and 4.9 dB at 60 degrees.
- **Wide gaps**, 3 to 7 mm at 10 GHz: VV within 3 dB in 62% of the looks at 45 degrees and 27% at 60 degrees.
- **Deep gaps**, up to half a wavelength in the filling: VV within 3 dB in 41% of the looks at 45 degrees, with single gaps 20 dB or more off, with or without the box. Near a resonance the 2-D file at another frequency says little about the tilted look.
- Coatings and raised parts: the box is not for them, as its hint says.

The guide names these limits.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore gaps_random.py CHECKOUT 2 60 [shallow|deep|wide] [study=CHECKOUT_WITH_THE_STUDY]
    OPENBLAS_NUM_THREADS=1 python -W ignore one_field_only.py OLD NEW 1 60
    OPENBLAS_NUM_THREADS=1 python -W ignore slot_rwg.py CHECKOUT RWG_SO
