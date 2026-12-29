# UPD-223, FREDDY: Verify candidates and Inverse Design agree on the worst case

Commit c6ed2d2dda71ee43128772822f94c3c47d56f45a. Corrects what the [fifth review](../../cross_review/results/fifth_round/tabs.md) found in UPD-221. Result: right, merged into `main` on 2026-12-29.

**The fault:** with nine or more tolerances by layer, Verify candidates could pass a design that Inverse Design had shown to fail.

| Design | Limit | True worst reflection | Verify before | Verify now |
| --- | --- | --- | --- | --- |
| 9 tolerances | -13 dB | -12.88 dB | -13.53 dB, passes | -12.88 dB, fails |
| 12 tolerances | -15 dB | -14.77 dB | -15.29 dB, passes | -14.77 dB, fails |

The true values come from [my own field solver](../../cross_review/results/fifth_round/scripts/tabs/verify_truth.py) at places inside the tolerances.

**Now** Verify climbs from its cases at every frequency and angle, and reports the highest of all refinement levels with its condition.

**Checked**
- [Both designs](../../cross_review/results/fifth_round/scripts/tabs/f_verify.py): the right value on every level and at all four settings.
- [Random absorbers](../../cross_review/results/fifth_round/scripts/tabs/f_rate.py) with 9 to 15 tolerances: 59 of 59 within 0.03 dB of the highest value found. Before, 5 of 72 were more than 0.05 dB too low, at most 0.44 dB.
- [Random pages](../UPD-221/pages_random.py) of design, layers and Verify: 135 runs, all right.
- Tests: complete run on Linux together with UPD-222, 120 of 120 files; on Windows, 106 of 106 files, the 14 probes and 5,395 random actions without an error. 1,252 random actions on the FREDDY tab on Linux without an error. In the recorded results only Verify's worst case has moved, by 0.00007 dB.

**Time:** Verify takes 1.4 to 2 times as long, such as 3.4 instead of 1.7 s.

**Good to know:** in 1 of 59 designs, with 13 tolerances, Inverse Design's own value was 0.24 dB too low, as before. Verify then finds the right one.
