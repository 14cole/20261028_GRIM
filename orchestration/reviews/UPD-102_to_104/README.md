# UPD-102, 103 and 104: corrections from the skeptical review

The four reviewers of `main` reported 42 findings ([overview](../../cross_review/results/README.md)). These three updates correct those of GHOST, the PO Solver and Assembly. The numbers of the findings are those of the reports.

- **UPD-102, GHOST 2-D:** `1a2d6b20`
- **UPD-103, PO Solver:** `c4febbf0` and `abad0b84`
- **UPD-104, Assembly:** `7e572fc6`

**State: right, all three, and in `main` since 2026-12-26 (`5dd22e0a`).** I repeated every finding on the new version, tried cases that the sessions had not, and tested the three together. One small gap is left in UPD-103 (see below). `main` had it for every file name, now it is left for unusual ones.

## GHOST 2-D (UPD-102)

| Finding | Now |
|---|---|
| 4. The record named the wrong potential after a second solve | It names `core` alone, in the result and in both channels. The fields are the same |
| 3. The FMM kept a little more than its limit | Checked once more at the end: 47 and 48 MiB are refused, 49 and 52 MiB are solved. The body needs 48.3 MiB |
| 2. The exact cylinder lost digits for a material like a hollow | My 30 cases are within 0.01 %. Thin layers with a very small wave number are still refused, 132 of 3,000 random values instead of 116 |
| 1. Round bodies of a very weak material | The guide names the panels that such a material needs. Its numbers agree with my table |
| 5, 6. A commit in a list, and a sentence in the guide | Both right |

I compared the exact cylinders and spheres with my own calculation in 60 digits, on materials with a small wave number: 41 random bodies, 87 values, largest difference 2.6e-13. On the first 15 bodies, `main` was off by 6e-8 in one value.

## PO Solver (UPD-103)

| Finding | Now |
|---|---|
| 3. Show in Plotting drew the wrong run | Plotting draws what the tab draws. Where it can't show all of a run, the tab names it. Right in 13 combinations of two or three runs, each in two orders |
| 8, 9. A file of another program was replaced without a question | It is kept, and the result gets the next free name. "Yes" counts for one run only |
| 4. A result that was saved anew was drawn with old values | The tab reads it again and says so, before it is drawn or handed over |
| 5. A coating that changes while the mesh is read | The run fails and names the file |
| 1. Triangle shells on the quads of Exodus solids | 400 random meshes of hexes, wedges and tets with a known skin, twice: none is wrong. On `main`, 334 of the first 400 were |
| 13. A mesh without area | Refused. Real meshes from one micrometer to 10 km, and very thin ones, are still read |
| 2, 6, 10, 11, 14. Small things in the plot, the bounces and the lists | All gone |
| 7. A sphere at the stated limit | One sentence in the guide. It fits my numbers |
| 12. A list keeps a closing 360° | No fault, nothing changed |

The note about Plotting stands beside the entries, not under the plots, and is whole in a window of 1280 × 720.

**The gap.** If the name of a result is typed with two dots, such as `../folder/name`, or the mesh with a path that is not whole, a file that another program saves during the run is still replaced without a question. The tab and the solver then spell the same path differently. Tried: one spelling for all paths of the tab ([one_spelling.diff](one_spelling.diff)). With it, all cases are right and the 50 tests of the tab pass.

**A small thing beside it.** If the earlier result of that name is in the list too, the message "… was saved by another program meanwhile, and is kept" is replaced at once by "… has changed". Nothing is lost, but the reason for the new name can't be read.

## Assembly (UPD-104)

| Finding | Now |
|---|---|
| 4. Body or added parts missing from Results | Results and the Interference page find a channel by the same names as the build |
| 5. Two vehicles, one parts file | A run without a window refuses to replace the parts file of another vehicle. Its own can be replaced. Right with wings and with lines, in both orders of the names |
| 2. A line that reaches further on one side | Refused, the ends count now |
| 3. The last sample of a closed sweep | 359° goes to 360°, and a step up from 330° too |
| 1. "Correct slanted looks" ends at 60° | The tooltip says so |
| 6, 7, 8. Two messages, two points over each other, a test | Both messages appear, the front point is picked, the test is quiet. Picking is as fast as before |
| Decimal angles on a German Windows | 47.5 and 47,5 both give 47.5, and Enter changes nothing |

## All three together

| Check | Result |
|---|---|
| Linux | 88 of 88 files, 951 tests, 13 of them new. All 2,330 recorded results are the same as on `main` |
| Windows | 74 of 74 test files, 14 of 14 probes, GHOST alone 424 tests |
| Random use | 8,384 actions on Windows and 2,199 on Linux without an error |
| The new tests on the code of `main` | They fail there, as they should |
| Earlier checks of files dropped on the tab, dots and pictures (UPD-096, 097, 099) on Windows | As before |
| My new checks on Windows, with and without the tried remedy | The same as on Linux |

## Not a fault of these updates

- An Exodus mesh with one triangle shell over half of a quad side has a hole there. It is the same on `main`, and the tab says that the mesh has holes.
- On a system with a decimal comma, such as a German Windows, the phase offset, the delay and the coordinate of Plotting's IQ page show 2.5 and become 25 when you press Enter. Most other boxes of Plotting take a point, but drop a typed comma, so 2,5 becomes 25 there ([german_plotting.py](german_plotting.py), [german_boxes.py](german_boxes.py)). It is the same on `main`. The Plotting session knows.
