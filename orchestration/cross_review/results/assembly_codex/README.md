# Codex's review of the Assembly tab

On `main` 77ac60b6, 2026-12-29: [Codex's report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8195090684) and
[the Assembly session's answer](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8195448872), which repeats every finding with its own scripts.
Below is what the orchestrator session measured itself, on the example rocket unless noted, with the scripts in [scripts/](scripts/).

| | Finding | Measured here | What happens |
|---|---|---|---|
| A1 | Lines that share a stretch count it twice | With Mirror x, two lines of about 10 in: overlaps up to 0.6 in are built, and up to 32 of 4,320 samples of the vehicle are more than 3 dB off, at most 18.7 dB; within 30 dB of the peak at most 0.76 dB. From 0.7 in on it is refused. Without Mirror nothing is ever said: 5 in shared of 19.4 in give +1.99 dB at broadside, 9 in +3.31 dB, single samples of the vehicle are up to 16.5 dB off | To be fixed for any two lines of one response |
| A2 | A part's field along its outward direction can trade VV and HH | Right in VV and HH when the sweep starts at 0 degrees or the other frequency is as weak; traded at 3 GHz when the sweep starts at -90 degrees and 2 GHz is 80 dB stronger | To be fixed: one scale per frequency |
| A3 | Of two frequencies less than 1 kHz apart the lower one is used | At 500 Hz the lower one, at 2 kHz the right one | To be fixed: the nearest one |
| A4 | A shallow groove that the body has already is added again | 8 instead of 5 with a groove of 0.9 mm beside one of 10 mm; refused, as it should be, with 1.1 mm | To be fixed: only the drawing leaves it out |
| A5 | A 3-D part in place whose file holds two fields for 0 and 360 degrees | 4 at 0 degrees, 1 at 1 and 359 degrees | To be fixed: refused, as for placed parts |
| I1 | A copy of the vehicle that fails removes the whole new folder | A file that someone else put there meanwhile is gone | To be fixed: only what the copy made |
| I2 | A placed part whose HV differs from its VH | VH is their average, a quarter for HV = -0.5 VH, and no note says so; a part in place gets the note | To be fixed: the same note |
| I3 | A missing 2.000002 GHz is reported as "2 GHz" | So | To be fixed: more digits |
| A6, A9, A11 | Slanted looks beyond 60 degrees with a short line, the look exactly along a line, coarse chords | Not repeated; the Assembly session's numbers and reasons fit the code | One sentence each in the guide |
| A7, A8, A10 | A weak channel's sampling, a low wall under a grazing ray, no coupling between parts | Not repeated: limits of the method, or meant that way | Nothing |
| O1 to O3 | Three ways to save a few seconds | Not repeated; the gain in a whole build is small | The user decides |

The same point twice in one CSV is refused already (`points_twice.py`).

Start: `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore scripts/a1_overlap.py CHECKOUT`; `a2_to_i3.py CHECKOUT [a1 a2 a3 a4 a5 i1 i2 i3]` runs the others.
