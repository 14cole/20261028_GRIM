# UPD-253, Assembly: a shallow gap that ends in the corner of a flare, and a sentence for the guide

Commits 258d21b5848eb1da65649c11d7c6a0d4fea382c1 (the gap) and 7ee3eee8b890a979550a01a33183331e10ab8054 (the guide). The last two points of the [review of UPD-247](../UPD-247/README.md).

**Result: right.**

**The fault:** a joint around a round body can hold a deep and a shallow gap. If the shallow one ended exactly in the corner where the body gets wider, GRIM didn't find it. Now it does, in front of the corner and behind it.

## Checked

| Script, new seeds | Before | Now |
| --- | --- | --- |
| [`gap_by_flare.py`](../UPD-247/gap_by_flare.py), seeds 2 and 3, 500 bodies each with both gaps | missed only at the corner | 0 missed, 0 false |
| the same bodies with the deep gap alone | 0 false | 0 false |
| [`gap_outlines.py`](../UPD-229/gap_outlines.py), seeds 6 and 7, outlines drawn with other points and decimals | 0 of 465 wrong | 0 of 465 wrong |
| [`rounded_pairs.py`](../../cross_review/results/sixth_round/scripts/rounded_pairs.py), seed 4 | one gap in each of 520 pairs, the right file each time | the same |

The change was read completely. The straight piece of the outline that a gap leaves and comes back to may now end at a corner where the gap begins or ends, but it must still run on beyond the gap at the other end. So a curve that is only drawn with other points doesn't count as a gap.

The guide now says when the difference of two runs in GHOST can be several dB off with **Mesh** on **Automatic**, and what to do then. That fits what I [measured](../../cross_review/results/codex_second_round/README.md#narrow-seams-in-wide-panels-ghost-item-1).
