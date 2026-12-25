# UPD-079, 080 and 081: Overlap and Join across a full turn, Azimuth vs. Downrange with its own colors

Commits `4873d0b1`, `5331a51e` and `b85107c7` of the Plotting session. The owner chose all three on 2026-12-25.

**State: right.**

- **Overlap** takes 350 and -10 degrees as one direction, as Align does since UPD-076. A SENTRi file from 0 to 355 degrees and a PO Solver result from -180 to 175 keep all 72 directions. Until now half of them were lost without a word.
- **Join** stores each direction once. Until now the same two files gave 108 azimuths instead of 72. Where the samples of one direction differ, both stay, as before, and the status line says so.
- **Azimuth vs. Downrange** no longer takes over the color limits that GRIM had fitted to an ISAR image. The next image gets its limits back. Limits that the user typed stay for all of these plots.
- **A change in looks:** the automatic color scale of Azimuth vs. Downrange now ends 60 dB below the peak, as in the ISAR images. It went down to the deepest null.

## What was checked

| Check | Result |
|---|---|
| All three commits read, with every caller | Sound |
| `overlap_join.py`: 2 to 4 files with sweeps drawn by lot (a turn, closed, a sector, with holes, longer than a turn; several channels and bands; four ways of storing), against the definition of a direction. For Join also: nothing is lost, and nothing is stored twice | 19,500 cases right. On `main` before: 400 cases gave 472 wrong lines |
| `buttons.py`: Overlap, Join and the difference by their buttons in the window, with a SENTRi file and a PO result of a known field | Right, and so is what the status line says. On `main` before: 6 of 7 wrong |
| `solver_files.py`: files that GRIM's own solvers computed twice, from 0 to 355 and from -180 to 175 degrees | Overlap right for all. Join right for GHOST 2-D and one of five bodies of the PO Solver, see below |
| `color_walk.py`: ISAR images, composites and Azimuth vs. Downrange in any order, with typed limits, the peak button, dB and linear, other datasets, shared and separate color bars | 434 steps right. On `main` before: 17 of 103 wrong |
| The same scripts on Windows, with real fonts | 9,000 cases, all buttons and 523 steps right |
| The full tests with all six Plotting updates | Linux 79 of 79 files, Windows 65 of 65 test files and all 14 probes, see `../UPD-075_to_077/README.md` |

## Offered, not needed for the merge

**Two runs of the PO Solver still give directions twice after Join**, as before this update. The two runs differ by 1e-13 of the peak or less, but Join compares each sample with itself. In a deep null, or in a cross-polarized channel that is zero, such a difference is the whole sample.

- The remedy at the source is one line in the PO solver (`../UPD-078/tried_same_look.diff`), which I pass to the Assembly session. With it all these files join to 72 azimuths. **The Assembly session has taken it into UPD-078.**
- `tried_join.diff` compares with the strongest sample of the files as well: samples that differ by less than 1e-6 of it count as equal. It also helps files from other programs. The 16 tests of Overlap and Join and 2,500 of my cases pass with it. It is only an offer.
