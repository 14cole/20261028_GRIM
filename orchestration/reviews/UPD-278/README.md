# UPD-278, PO Solver: Full wave makes finer triangles along sharp edges and at pointed tips

Commit `8cb0f662`, on top of `main` b443c78a; merged as `a32ff066` on 2027-01-01. The owner said yes to it on 2026-12-31. The study behind it is [full_wave.md](../accuracy_goal/full_wave.md). It went into `main` together with [UPD-279](../UPD-279/README.md), the smaller share of the magnetic equation.

**Result: right, after one return.** Of the looks above -40 dBsm of four finned vehicles 99.55% come within 3 dB, 96.9% with `main`. It costs memory: 1.2 to 1.5 times as much in most cases, so the highest frequency that fits drops by 4 to 10%. Runs without **Full wave** give the same files as before.

## What it does

At a sharp edge or a pointed tip the current rises steeply, and triangles of even size can't follow it. Now every triangle that touches an edge which turns outward by more than 42 degrees is cut along it, at a third of its height, and so are the sides that leave a pointed tip. Edges that turn inward, as at the foot of a fin, are not cut. The time and memory that the tab tells first count the new triangles.

## Accuracy

Looks above -40 dBsm against the [finer references](../accuracy_goal/references), my own runs ([`against_references.py`](against_references.py)), `main` → UPD-278:

| Vehicle | 1.5 GHz, within 3 dB | within 1 dB | 3 GHz, within 3 dB | within 1 dB |
|---|---|---|---|---|
| Four canards | 98.1 → 99.8% | 88.5 → 98.7% | 96.0 → 99.8% | 77.5 → 97.3% |
| Mid wings and tail fins | 97.0 → 99.8% | 78.7 → 97.0% | 95.0 → 99.2% | 72.1 → 92.2% |
| Straight wings and a tail | 97.9 → 99.9% | 83.8 → 98.7% | 94.7 → 99.7% | 69.9 → 96.2% |
| Finned rocket | 100 → 100% | 96.7 → 99.8% | 96.4 → 98.2% | 81.9 → 90.6% |

Together 52 of 11,539 looks are 3 dB or more off (359 with `main`), by up to 9.6 dB (29.5 dB with `main`). Within 30 degrees of the nose 98.5% of the looks are within 3 dB (96.1%).

With a thin dielectric coating (1.4+65j ohm) at 1.5 GHz:

| Vehicle | Coated | Within 3 dB | Most off |
|---|---|---|---|
| Four canards | body | 98.5 → 100% | 15.7 → 2.4 dB |
| | all over | 99.0 → 99.9% | 5.6 → 3.8 dB |
| Straight wings and a tail | body | 97.9 → 99.9% | 10.6 → 5.2 dB |
| | all over | 97.0 → 99.7% | 11.6 → 5.0 dB |

Round bodies of bare metal against GHOST's exact solution, 0.5 to 5 GHz, the largest miss at any level, deep nulls too ([`known.py`](../UPD-274/known.py)):

| Body | `main` | UPD-278 |
|---|---|---|
| Cone with a sharp rim | 23.0 dB | 5.7 dB |
| Lens with a knife edge | 15.8 dB | 8.8 dB |
| Can with a groove | 10.1 dB | 6.5 dB |
| Pointed body (spindle) | 9.7 dB | 4.2 dB |
| Can with ribs | 7.5 dB | 2.7 dB |
| Can | 5.6 dB | 2.2 dB |
| Thin tube | 5.0 dB | 1.5 dB |
| Deep duct | 3.5 dB | 1.6 dB |
| Disks, 36 and 2 mm thick | 3.2 and 2.5 dB | 1.4 and 1.1 dB |
| Ball | 0.04 dB | 0.04 dB |

Coated round bodies against GHOST's exact solution, all levels, with both updates ([`coated_round.py`](../UPD-275/coated_round.py)):

| Bodies | Looks | Within 1 dB | Within 3 dB |
|---|---|---|---|
| Nine shapes coated all over, 0.5 to 3 GHz; magnetic, dielectric, 100 and 377 ohm | 77 pairs of curves | 94.9 → 96.5% | 98.1 → 98.3% |
| Seven shapes coated in part, 13 cases, 0.75 to 3 GHz; magnetic and 377 ohm | 89,776 | 94.3 → 96.6% | 99.4 → 99.7% |
| Of these: faces of a thin disk coated, its rim bare | six pairs of curves | 74.8 → 86.1% | 97.0 → 99.1% |
| Disks, 36 and 2 mm thick, coated with 5-150j ohm, which absorbs next to nothing | six pairs of curves | 45.4 → 54.3% | 87.9 → 88.9% |

The first line has a ball with 377 ohm, which returns next to nothing; without it 97.2 → 98.8% are within 1 dB and 99.4 → 99.7% within 3 dB. On the disk with a bare rim the largest miss within 20 dB of the strongest look went from 5.2 to 4.1 dB.

## What came back with the first form

**1. A test failed on Windows.** `test_a_partly_coated_body_returns_what_ghost_says` compared every look, also one 32 dB below the strongest. With the corners moved by a trillionth of a meter that look is 0.75 to 1.25 dB off in every version ([`scatter.py`](scatter.py)), and the limit was 1 dB. The test now compares strong looks only.

**2. Round bodies drawn with 12 to 16 sides took four to five times the memory.** Their long edges bend by 22.5 to 30 degrees, and the cut began at 22 degrees. That rule was mine: it stood in the trial that I had sent along. Now the cut begins at 42 degrees. Finned rocket and mid-wing vehicle at 3 GHz, 360 looks ([`few_sides.py`](few_sides.py)):

| Body, sides | `main` | First form | Now, told | Now, real |
|---|---|---|---|---|
| Finned rocket, 12 | 2.1 GB | 8.9 GB | 2.8 GB | 2.5 GB |
| 16 | 2.1 GB | 11.0 GB | 2.8 GB | 2.5 GB |
| 48 | 2.5 GB | 3.0 GB | 2.8 GB | 3.0 GB |
| Mid wings and tail fins, 12 | 3.6 GB | 16.0 GB | 7.1 GB | 5.0 GB |
| 16 | 4.3 GB | 19.2 GB | 7.0 GB | 5.9 GB |
| 48 | 5.0 GB | 6.8 GB | 7.1 GB | 6.7 GB |

Bends of 25 and 35 degrees need no cut: tubes that narrow with such a bend are within 0.2 dB of GHOST without it, at levels down to 40 dB below the strongest look ([`bends.py`](bends.py)). A disk whose rounded rim is drawn in six steps of 30 degrees is within 2.3 dB, deep nulls too.

**3. Two sentences in the guide** gave figures that were a little too good.

## What it costs

| | `main` | UPD-278 |
|---|---|---|
| Told memory at 1.5 / 3 / 5 GHz, finned rocket | 1.6 / 2.3 / 12.1 GB | 2.0 / 2.8 / 14.2 GB |
| Mid wings and tail fins | 1.7 / 5.1 / 28.4 GB | 2.4 / 7.1 / 36.3 GB |
| Highest frequency with 26 GB free, bare metal, four vehicles | 6.2, 6.0, 5.0, 4.9 GHz | 6.0, 5.6, 4.7, 4.5 GHz |
| Coated all over | 4.2, 4.1, 3.4, 3.3 GHz | 4.0, 3.7, 3.1, 3.0 GHz |

The order is finned rocket, four canards, straight wings, mid wings. What the tab tells is 0.98 to 1.13 times what the real triangles need, on the example rocket from 1 to 8 GHz and on the vehicle with mid wings from 1 to 4 GHz.

## Checked

Everything here ran on the version that `main` gets, with both updates.

- Complete runs, Python 3.11: 129 of 129 files (115 test files and 14 probes) on Linux and on Windows ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53082193995)). On the Windows version one guide still had older numbers, nothing else differs.
- The 23 tests of Full wave also pass on Python 3.13.
- Without **Full wave** the files of 9 runs, bare, coated, in blocks and with "Solve the round body with GHOST", are the same as `main`'s in all 24 entries ([`same_files.py`](../UPD-274/same_files.py)).
- The triangles of 46 bodies are those of the trial on which the accuracy was measured.
- The solver cases of the review of UPD-274 (two bodies apart, one inside the other, touching, crossing, open, turned inside out, in millimeters): right or refused as before ([`odd.py`](../UPD-274/odd.py)).
- The tab, used as a person would: bare metal, a coating on the whole body, on one block, two coatings, a coated area, canceled runs, runs that need too much memory, and 489 odd entries for the frequency. All right, as before. The example rocket at 1.5 GHz took 1.24 GB bare, 4.14 GB coated all over, 1.73 GB with the nose coated and 2.42 GB with two coatings; told were 1.5, 4.3, 1.8 and 2.4 GB.

## Left as it is

- Thin sharp parts are still the hardest: a lens with a knife edge is up to 8.8 dB off in single weak looks.
- What GRIM tells before it has made the triangles is 0.4 to 1.8 times the real number for small thin plates, disks and rings. The number is corrected a few seconds later with the real triangles, as before.
