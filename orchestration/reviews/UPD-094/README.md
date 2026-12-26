# UPD-094: the exact fields of absorbing layers are right

Commit `dd5fade0` of the GHOST session, on `main` d13e1d60. The owner asked for the correction and the tests on 2026-12-26.

**State: right.** No result of GHOST changes. What changes are the exact formulas in `tools/GHOST/validation` that GHOST is compared with. For layers that absorb strongly they were wrong. The solver was right.

I calculated the same bodies a second way, with formulas of my own in 60 digits and more (`other_series.py`), and compared.

| Check | Result |
|---|---|
| 90 random bodies: cylinders with a core of metal, an impedance or a material under up to three layers, and spheres, 601 values | All agree with my calculation, largest difference 3e-12 |
| 12 more with another choice of random numbers | The same |
| `main`'s old formulas on the same bodies | Metal spheres under one to three layers: 22 of 48 wrong, by up to 49 dB, eight of them without any value |
| The example of the submission: metal cylinder of 0.12 m under 6 mm of absorber at 10 GHz | `main` is 0.336 dB off for TE and 0.136 dB for TM, as the session says. Now the difference is 1e-14 dB |
| The new tests of Dense and the FMM against the exact fields | Pass on Windows and Linux |
| Recorded results | All 2,330 identical. One text differs as announced: the list of files that no other list names has one more |
| All tests and probes, together with UPD-091 and UPD-092 | Windows 72 of 72 files and 14 of 14 probes, GHOST alone 424 tests, 7,244 random actions without an error. Linux 86 of 86 files |
