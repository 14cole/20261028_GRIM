# UPD-257: a frequency gives the same alone as in a run with others

PO Solver session, commit `1c7f5215`, on top of [UPD-256](../UPD-256/README.md). Reviewed on 2026-12-30. The fault is F5 of [Codex's extended PO Solver review](../../cross_review/results/po_codex/README.md).

**Result: right.** Until now the highest frequency of a run decided how finely the bounced rays were split, for all of its frequencies. So a level could change when a higher frequency was added. Now each ray and each of its parts count only for the frequencies that need them.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, twice | no fault found |
| The example rocket at 1, 3 and 5 GHz, alone and together with 10 GHz ([`one_or_many.py`](../../cross_review/results/po_codex/scripts/one_or_many.py)), bare and with a coated nose | 0 of 160 levels differ at each frequency |
| [`alone_or_together.py`](alone_or_together.py): 61 random bodies with up to 2, 3, 6 or all bounces, two to five frequencies in any order, some twice, bare or coated, one or two workers | 1 differs, by at most 0.01 dB. With the version before, both bodies tried differ, by up to 0.6 dB |
| The same without bounces, 91 bodies | 2 differ, by at most 0.01 dB |
| `alone_or_together.py same`: one frequency alone, before and now, 89 bodies | the same numbers to the last digit |
| [`long_lists.py`](long_lists.py): 2 bodies with 520 to 700 frequencies, more than the 500 that GRIM takes at once | the same as each frequency alone |
| [`several_in_one.py`](../UPD-235/several_in_one.py): 84 bodies with other solids drawn inside them | no level changes, as before |
| The tests with Python 3.13, the complete Linux and Windows runs together with UPD-256 and 258 to 260 | all passed |
| What a run tells about rays that go on after the last bounce | right on all of them |

**The 0.01 dB that are left** come from the edges at joints between solids, not from the bounces. With a lower frequency in the run the search for the other solid goes farther and can find a nearer partner. The cause is passed on to the PO Solver session.

## The price: bodies with long hollow pipes take longer

CPU time of one run on one core ([`run_time.py`](run_time.py)), 72 looks, all bounces, before and now:

| Body | 1 frequency | 4 | 12 | 21 | 41 |
| --- | --- | --- | --- | --- | --- |
| Example rocket | the same | 2% longer | | 3% | |
| Rocket with four airfoil fins | the same | 2% | | 3% | |
| Rocket with a round pipe five diameters deep in its rear | the same | 33 to 43 s | 34 to 55 s | | |
| Hollow pipe ten diameters long, open at one end | the same | 35 to 56 s | 41 to 87 s | | 43 to 105 s |

Before, all frequencies shared the finest rays. Now the lower ones follow coarser rays of their own through up to 50 bounces. [UPD-258](../UPD-258/README.md) takes only a little of this back: 84 s instead of 87 s with 12 frequencies, 97 s instead of 105 s with 41.

**A remedy, tried here and built in [UPD-262](../UPD-262/README.md):** rays are split for whole octaves of the wavenumber only, three lines in `_follow` ([`octaves.diff`](octaves.diff)). Then most frequencies of a run share their rays again. CPU seconds with UPD-256 to 260, measured side by side:

| Body | Frequencies | As in `main` | Whole octaves |
| --- | --- | --- | --- |
| Hollow pipe ten diameters long | 1 | 31.8 | 32.4 |
| | 12 | 76.5 | 53.6 |
| | 41 | 90.7 | 52.8 |
| Rocket with a round pipe five diameters deep in its rear | 12 | 51.9 | 42.0 |
| Example rocket, rocket with four airfoil fins | 1, 21 | | the same within 2% |

A frequency still gives the same alone as with others: 0 of 24 random bodies differ. Levels are as close to much finer rays as before ([`octaves.py`](octaves.py), 8 random bodies from three seeds, half of them pipes): 2.6, 4.5 and 0% of the levels are more than 1 dB off as in `main`, and 1.8, 3.1 and 0% with whole octaves. The price: with one frequency these bodies took 0, 20 and 8% longer.

## Start

`python -W ignore alone_or_together.py CHECKOUT SEED SECONDS [show] [edges]`, `python -W ignore run_time.py CHECKOUT BODY FREQUENCIES [coated]`, `python -W ignore long_lists.py CHECKOUT SEED SECONDS`.
`python -W ignore octaves.py CHECKOUT_WITH_THE_TRIAL SEED SECONDS` (15 minutes with 300 seconds).
