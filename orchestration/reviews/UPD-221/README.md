# UPD-221, FREDDY: the highest reflection is searched inside the tolerances, not only at fixed cases

Commit a3d328f58b6272d70a7954e17be0d4b1827e2298, one commit on `main`, which the owner approved in the FREDDY session. Reviewed on `main` 9afda8b1 (tree 1bf6c8aafa034a840cfe704348d572127394bc58), and together with UPD-220 (tree e7ad517b859e832ab8b6259a4b171d18a21eb7d2).

Until now FREDDY judged tolerances at the corners of the box and a few points along its axes. A narrow resonance between them went unseen. Now a search climbs from the most promising of these cases to the highest reflection inside the box: on the Impedance and Off Angle pages, in Inverse Design, in Material Mix, and in Verify candidates.

**Is the search right?** I compared it with a solver and a search of my own (a fine grid, then climbs from its highest points).

| Check | before | with UPD-221 |
| --- | --- | --- |
| [One scale for all layers](worst_random.py), 4,198 random stacks: below the true highest reflection | up to 1.17 dB, more than 0.1 dB in 4% | at most 0.02 dB |
| [Tolerances for each layer](worst_random.py), up to 16 of them, 540 random stacks | up to 3.45 dB, more than 0.1 dB in 42%, more than 1 dB in 2.6% | at most 0.25 dB, more than 0.1 dB in 0.2% |
| Is a reported value really reached inside the tolerances? | | yes, always (3e-14 dB) |
| [Inverse Design](pages_random.py), one scale, 38 searches, against every design searched by brute force | | the listed designs are the best ones, gaps within 0.001 dB |
| [Inverse Design](pages_random.py), tolerances for each layer, 23 searches | | gaps right, the last listed design at most 0.03 dB worse than the best one left out |
| [Material Mix](pages_random.py), 2,495 recipes, all five targets | | within 0.002 dB |
| [Verify candidates](pages_random.py), 87 runs with random stacks | | right |
| Verify candidates, good absorbers with nine or more tolerances by layer (found later, see below): below the true highest reflection | 1.8 and 1.3 dB in two examples | 0.6 and 0.5 dB in these two, more than 0.1 dB in 5 of 123 random ones |
| [Bounds of impedance and reflection](bounds.py), old against new, 250 random stacks with sheets, directional and lossless layers | | nominal values the same, the new bounds always hold the old ones, the same 2 stacks refused |
| [Inverse Design stopped at random places and resumed](stopped.py), 10 searches | | the same list as without a stop; Cancel takes effect at once |

**Found after the merge by the [fifth review](../../cross_review/results/fifth_round/tabs.md), repeated by me: with nine or more tolerances by layer, Verify candidates can pass a design that Inverse Design has shown to fail.** One absorber reads -12.88 dB in Inverse Design (limit -13 dB, fails) and -13.53 dB in Verify (passes by 0.53 dB). Inverse Design is right. Verify reports the last refinement level even if a coarser one found a higher value, and it climbs only from the peaks of the cases, not at every frequency and angle. Climbing everywhere gives the right value on every level and takes 1.4 to 1.8 times as long. Passed on to the FREDDY session.

**What changes for the user:** upper bounds, gaps and worst reflections can come out higher than before, by up to 1 dB in most stacks and more at narrow resonances. That is the correction. Rankings can change with them. Nominal values, average and yield scores are the same. The guide and the page's texts say what is searched and what is not.

**Time** ([script](times.py))

| | before | with UPD-221 |
| --- | --- | --- |
| Off Angle with tolerances, 161 frequencies and 81 angles | 2.1 s | 8.0 s |
| Off Angle with tolerances, 641 frequencies and 171 angles | 9.4 s | 57.9 s |
| Impedance, 401 and 4,001 frequencies | 2.9 and 29.2 s | 2.6 and 33.5 s |
| Inverse Design, 7,776 designs, one scale | 4.2 s | 4.8 s |
| Inverse Design, 162 designs, tolerances for each layer, 13 and 57 frequencies | 16 and 42 s | 18 and 59 s |
| Material Mix, 121 frequencies | 3.4 s | 4.3 s |

Off Angle on a very fine grid takes about six times as long. It runs in the background, without a button to stop it.

**Tests:** 119 of 119 files on Linux together with UPD-220. Of 2,308 recorded numbers four changed, all as expected (bounds and worst reflections with tolerances, by at most 0.03 dB in the examples). FREDDY's 187 tests also pass on Python 3.13. 1,214 random actions on the FREDDY tab without an error. Windows (run 52543354554): 105 of 105 test files at the first try, 3,641 random actions without an error, 14 of 14 probes (FREDDY's with the new search as the truth, run 52548936745).

My own [probe](../../checks/probes/probe_freddy.py) took the fixed cases as the truth. It now has a fine search of its own, and it passes with `main` and with the update.
