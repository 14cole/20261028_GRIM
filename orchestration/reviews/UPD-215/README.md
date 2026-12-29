# UPD-215, PO Solver: looks into a round pipe no longer lose the rays that a hollow wall splits

Commit d341e13ca13c520ccedcc6eb56318fcd1dcfd7a8, taken by itself on `main` 400f3d1b with UPD-214 (tree e91ccdc2fd783f78b7b8c2dfbe24d29646050aaa). Fault 1 of the [second review of the PO Solver](../../cross_review/results/second_round/po_solver.md).

A tube of rays that lands on too much of a curve goes on as four. The four stayed in the plane of the triangle that the middle had hit. On a hollow wall that is behind the skin, and their next leg was dropped. Now each part is followed to the place where it lands itself.

**Against GHOST's exact solution** ([po_pipe_exact.py](../../cross_review/results/second_round/scripts/po_pipe_exact.py)): missile with a tailpipe 0.24 m wide and 0.6 m deep, bare metal. Average less exact, VV/HH in dB:

| Off the tail | 10 GHz, 36, 72, 144 sides | 4 GHz, 36, 72, 144 sides |
| --- | --- | --- |
| 3 to 15 | -1.7/-2.1, -1.6/-2.0, -1.6/-2.1 | +0.1/+1.7, +0.1/+1.7, +0.1/+1.7 |
| 18 to 30 | -3.7/-3.1, -3.4/-3.1, -3.4/-3.1 | -4.2/-2.0, -4.1/-1.9, -4.1/-1.9 |
| 33 to 45 | +1.6/-1.7, +1.3/-1.6, +1.5/-1.5 | -1.1/-2.9, -0.8/-2.8, -0.5/-2.0 |
| 48 to 63 | +0.5/-0.7, +1.1/0.0, +0.8/-0.9 | -0.4/-1.8, -0.3/-1.8, +0.2/-2.2 |

Before it was up to 11.8/13.1 dB too low at 10 GHz and 6.6/8.3 dB at 4 GHz, and it depended on the number of sides. Single looks stay further off: 46 to 55% are within 3 dB of exact, before 30 to 57%.

**What does not change**

- Bodies with flat walls (step, three faces, channel, duct, small aircraft), bare and coated: the same to the last digit.
- [Rocket with four fins](finned_rocket_tubes.py), 4 GHz, 182 looks: the same to the last digit, also with 16 times as many tubes. No tube is split there after its first leg.
- Round duct of 1.2 wavelengths in radius: up to 2.6 dB in 6% of the looks, bare; 0.02 dB coated.

**Limits:** the good averages are those of a straight pipe. [Three other round openings](pipe_shapes.py), also 0.24 m wide and 0.6 m deep, at 4 GHz (3.2 wavelengths wide), 36 sides, average less exact, VV/HH in dB, and looks within 3 dB:

| Opening | | 3 to 15 | 18 to 30 | 33 to 45 | 48 to 63 |
| --- | --- | --- | --- | --- | --- |
| Round bottom | before | +2.2/+0.4, 30% | -3.1/-2.5, 50% | -6.1/-7.0, 10% | +0.4/-4.7, 46% |
| | now | +2.0/+0.2, 20% | -1.8/-0.7, 65% | -3.0/-4.9, 30% | +1.7/-4.5, 42% |
| Step inside | before | +0.6/+1.3, 40% | -0.8/-6.7, 30% | -4.2/-1.7, 60% | -3.9/-1.6, 42% |
| | now | +0.6/+1.3, 40% | -0.7/-6.8, 30% | -4.2/-1.6, 60% | -3.1/-1.1, 42% |
| Flare, 0.14 m wide at the bottom | before | -1.5/-1.7, 30% | -3.3/+5.1, 0% | +5.2/+6.7, 25% | -1.8/+0.4, 42% |
| | now | -1.6/-1.7, 30% | -2.9/+5.2, 0% | +6.9/+7.6, 20% | -1.1/+1.3, 38% |

So the round bottom gets better, the step stays as it was, and the flare gets up to 1.7 dB worse at 33 to 45 degrees. At 8 GHz (6.4 wavelengths) the averages of the flare are within 5 dB, before and now, with 29 to 55% of single looks within 3 dB. At 2 GHz (1.6 wavelengths) the openings are too narrow for rays: averages stay up to 9 dB off, as before. Looks into a pipe take up to 1.23 times as long.

**Result:** right. Merged into `main` as `c750f51d0b5fd901c4d17079cfccb51abdbc21c0` on 2026-12-29. Complete tests with UPD-214 on 2026-12-29: [Windows run 52523509075](https://github.com/14cole/20261028_GRIM/actions/runs/52523509075): 103 of 103 test files, 14 of 14 probes, 3,069 random actions (seed 6707) without an error. Linux: 117 of 117 test files and probes, 2,308 recorded results the same as in `main`, none changed; 735 random actions on the PO Solver tab (seed 6739) without an error. The new test passes on Python 3.11 and 3.13.
