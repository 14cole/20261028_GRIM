# UPD-262: bodies with long hollow pipes run faster again with many frequencies

PO Solver session, commit `41aabfea`, on top of [UPD-261](../UPD-261/README.md). Reviewed on 2026-12-30. It is the remedy that I had tried for [UPD-257](../UPD-257/README.md) ([`octaves.diff`](../UPD-257/octaves.diff)), with a test of its own and a sentence in the guide.

**Result: right.** Since UPD-257 each frequency of a run splits its bounced rays where it needs to, so a frequency gives the same alone as with others. The price was that neighboring frequencies followed different rays through a long pipe. Now all frequencies between two fixed values, such as 3.05 and 6.1 GHz, split their rays at the same places and share them.

## Run time

CPU seconds of one run on one core, 72 looks, all bounces, `main` with UPD-256 to 260 and this version one after the other ([`run_time.py`](../UPD-257/run_time.py) `compare`):

| Body | Frequencies | Before | Now |
| --- | --- | --- | --- |
| Example rocket | 1 | 2.2 | 2.2 |
| | 41 | 3.1 | 3.0 |
| Rocket with four airfoil fins | 21 | 2.8 | 2.7 |
| Hollow pipe ten diameters long | 1 | 29.5 | 29.5 |
| | 12 | 73.6 | 51.7 |
| | 41 | 86.8 | 50.9 |
| Rocket with a round pipe five diameters deep in its rear | 1 | 29.8 | 30.2 |
| | 12 | 50.0 | 39.6 |

Part of the price stays. Side by side with the version before UPD-257, where frequencies still depended on each other, the pipe takes 51.2 instead of 35.1 s with 12 frequencies and 50.3 instead of 39.0 s with 41, and the rocket with the pipe 40.0 instead of 32.9 s with 12.

## Checked

| What | Result |
| --- | --- |
| The change, read completely | the three lines of my trial; no fault found |
| [`alone_or_together.py`](../UPD-257/alone_or_together.py), 20 random bodies with bounces and 80 with the edges alone: each frequency alone and in a run with one to four others | all the same, to 6e-16 of the peak |
| The same script, `same`: 89 random bodies at one frequency, my trial and this version | 86 the same to the last digit. The other three change with UPD-261, by less than 0.01 dB |
| How close the levels are to much finer rays | as in `main`, measured on the trial ([UPD-257](../UPD-257/README.md)); the session finds the same on 19 bodies of its own |
| The new test: the number of rays at 3.2 GHz, at 6 GHz and with four frequencies together | the same number |
| Random use of the PO Solver tab, 2,865 actions in five minutes | 0 errors |
| The complete Linux and Windows runs together with UPD-261, 124 test files each; the tests of the solver with Python 3.13 | all passed |

**Levels that move:** in bodies with a deep pipe single levels change, because some rays are split earlier. In the session's rocket with a pipe half of the 960 levels change by less than 0.15 dB and 24 by more than 3 dB, all of them 13 to 39 dB below the peak. Against the exact solution they are as close as before: 33 instead of 32% of looks within 3 dB in VV, 30 instead of 29% in HH. PO is far off in such a pipe in any version. I haven't repeated these three numbers.

The guide now also says what I found for [UPD-256](../UPD-256/README.md): of 36 corners with plates bent outward by 1 to 9.5 degrees, 88% of the looks are within 3 dB of the exact 2-D solution, and 97% if the faces are taken for a curve.
