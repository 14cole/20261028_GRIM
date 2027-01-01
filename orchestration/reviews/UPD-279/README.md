# UPD-279, PO Solver: a smaller share of the magnetic equation in Full wave

The owner said yes to it on 2027-01-01. The study behind it is [full_wave.md](../accuracy_goal/full_wave.md). It went into `main` together with [UPD-278](../UPD-278/README.md), the finer edges, and was checked with it: commit `852b41e3`, merged as `4b2e81a6` on 2027-01-01.

**Result: right.** Of the looks above -40 dBsm of four finned vehicles 99.7% come within 3 dB with both updates, 99.5% with the finer edges alone and 96.9% with `main`. The smaller share costs neither time nor memory, and it stays right on false resonances, closer than the old one.

## What it does

Full wave solves bare metal with the electric field equation and a small share of the magnetic one. The electric one alone has false resonances: at rare, narrow frequencies it returns a wrong field. The magnetic one takes them away, but is less accurate at sharp edges. The share goes from 0.05 to 0.01. That is one number in the code. Bodies coated all over don't use it and stay as they were. Time and memory stay the same.

## Accuracy

Looks above -40 dBsm within 3 dB of the [finer references](../accuracy_goal/references), my own runs:

| Vehicle | GHz | `main` | UPD-278 | Both |
|---|---|---|---|---|
| Four canards | 1.5 | 98.1% | 99.8% | 99.8% |
| | 3 | 96.0% | 99.8% | 99.9% |
| | 5 | 94.5% | 99.9% | 99.9% |
| Mid wings and tail fins | 1.5 | 97.0% | 99.8% | 99.8% |
| | 3 | 95.0% | 99.2% | 99.4% |
| Straight wings and a tail | 1.5 | 97.9% | 99.9% | 99.9% |
| | 3 | 94.7% | 99.7% | 99.7% |
| Finned rocket | 1.5 | 100% | 100% | 100% |
| | 3 | 96.4% | 98.2% | 99.2% |
| | 5 | 97.1% | 97.9% | 99.1% |

At 1.5 and 3 GHz together 33 of 11,539 looks are 3 dB or more off: 359 with `main`, 52 with UPD-278 alone. Within 30 degrees of the nose 99.2% of the looks are within 3 dB, before 96.1 and 98.5%. The largest single miss is 12.6 dB, on a look of -38.8 dBsm. Every look above -20 dBsm is within 3 dB, 99.6% of those between -30 and -20 dBsm (87.7% with `main`), and 89.6% of those between -40 and -30 dBsm (70.5%).

![Level and difference over azimuth, before and now](before_and_now_3GHz.png)

Four mid wings and four tail fins, 100 in long, 3 GHz, elevation 10: "before" is `main`, "now" is with both updates.

The references have the electric equation alone, so they favor a small share. Two other measures don't: the exact round bodies below, and a solver of the PO Solver session that isn't part of GRIM. By that session's own figures 99.8% of 5,774 looks are within 3 dB of it and 97.6% within 1 dB, with the finer edges alone 99.6 and 96.8%.

Round bodies of bare metal against GHOST's exact solution, 0.5 to 5 GHz, the largest miss at any level, deep nulls too ([`known.py`](../UPD-274/known.py)):

| Body | `main` | UPD-278 | Both |
|---|---|---|---|
| Can with a groove 3 mm wide and 20 mm deep | 10.1 dB | 6.5 dB | 3.3 dB |
| Cone with a sharp rim | 23.0 dB | 5.7 dB | 4.5 dB |
| Pointed body (spindle) | 9.7 dB | 4.2 dB | 4.0 dB |
| Lens with a knife edge | 15.8 dB | 8.8 dB | 8.8 dB |
| Can with ribs | 7.5 dB | 2.7 dB | 3.2 dB |
| Can | 5.6 dB | 2.2 dB | 3.0 dB |
| Can with a step of 2 mm | 2.9 dB | 1.5 dB | 1.8 dB |
| Deep duct | 3.5 dB | 1.6 dB | 1.7 dB |
| Thin tube | 5.0 dB | 1.5 dB | 1.7 dB |
| Disks, 36 and 2 mm thick | 3.2 and 2.5 dB | 1.4 and 1.1 dB | 1.3 and 1.1 dB |
| Disks with a rim rounded in 3 and 12 steps | 2.2 and 2.1 dB | 2.0 and 2.1 dB | 2.1 and 2.1 dB |
| Ball | 0.04 dB | 0.04 dB | 0.04 dB |

So the smaller share takes away what was wrong in the groove. The other bodies stay about as they were: the largest misses, in single deep nulls, move by up to 1.2 dB either way, and the share of looks within 1 dB by at most 0.1%.

Over all 21 round bodies and 0.5 to 5 GHz, 99.99% of the looks are within 3 dB and 99.7% within 1 dB (`main` 99.91 and 98.1%).

## GRIM's example rocket

60 in long, 1.5 GHz, elevations 0 to 30 degrees, looks above -40 dBsm, against a much finer solution with sides of 0.08 wavelengths and two cuts ([`example_rocket.py`](example_rocket.py)):

| Skin | | Within 3 dB | Within 1 dB | Largest miss |
|---|---|---|---|---|
| Bare metal | `main` | 99.4% | 90.6% | 5.2 dB |
| | Both | 100% | 99.5% | 1.8 dB |
| Coated all over, `magnetic_100mil.csv` | `main` | 98.8% | 92.5% | 7.1 dB |
| | Both | 99.9% | 98.3% | 3.9 dB |

Coated all over, 2 of 1,436 looks still miss by 3 dB or more (before 17), at -33.1 and -37.8 dBsm.

Of the ten azimuths that the check for the owner's PC looks at, one weak look moved by more than 1 dB: coated all over, 10 degrees off the nose at elevation 0, HH, from -30.1 to -33.5 dBsm. The finer solution has -35.8 dBsm there. So the new value is the closer one, still 2.4 dB too strong.

## On false resonances

Right on a false resonance each share is compared with what the electric equation gives a little beside it ([`two_shares.py`](two_shares.py)), elevations 0 to 30 degrees, looks above -40 dBsm. Each cell has the looks within 3 dB and the largest miss:

| Vehicle | MHz | No share | 0.05 | 0.01 |
|---|---|---|---|---|
| Four canards | 1,509.457 | 99.3%, 6.4 dB | 100%, 1.0 dB | 100%, 0.3 dB |
| | 1,509.500 | 99.3%, 4.4 dB | 100%, 1.0 dB | 100%, 0.3 dB |
| Finned rocket | 1,513.744 | 99.7%, 6.8 dB | 100%, 2.2 dB | 100%, 2.1 dB |
| | 1,513.778 | 99.9%, 3.3 dB | 100%, 1.4 dB | 100%, 1.3 dB |
| | 3,001.464 | 99.3%, 7.9 dB | 99.3%, 6.0 dB | 100%, 1.9 dB |
| Straight wings and a tail | 1,502.067 | 99.2%, 7.1 dB | 100%, 0.9 dB | 100%, 0.2 dB |

So 0.01 is enough to take the false resonances away, and it is closer than 0.05 in all six. For the mid wings and tail fins there was none near 1.5 GHz.

## Its test

The test that looked at the matrix is replaced by one that compares levels: a thin closed box a kilohertz beside its false resonance at 1,413.75 MHz, which the test finds itself. Without a share the levels are 6.4 to 11.5 dB off (limit: more than 3 dB), with 0.01 they are 0.01 dB off (limit: less than 0.2 dB), with 1 to 4 threads and with the corners moved by a trillionth of a meter ([`share_margins.py`](share_margins.py)).

## The whole of GRIM with both updates

- Windows, Python 3.11 ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53082193995)): all 115 test files and 14 probes, random use with 6,359 actions without an error, and the scripts of UPD-274 to 277, with the tab, coatings and canceled runs.
- Linux, Python 3.11, on exactly the version that `main` gets: all 115 test files and 14 probes, random use with 3,623 actions without an error, and the scripts of UPD-274, 275 and 277 for the tab.
