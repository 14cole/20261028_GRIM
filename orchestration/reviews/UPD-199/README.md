# UPD-199, PPT: sectors, shared frequencies, and files that count their azimuths differently

It corrects faults of the [second review round](../../cross_review/results/second_round/README.md) and of the second Codex review of PPT.

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8180119082), `c75e7f6e` (four commits; the first two were sent back for the points below).

**State: approved.**

## What was checked

- **Files that count the same directions differently** (0 to 350, −180 to 170, 90 to 440 degrees, degrees and radians, 64 and 32 bits): 2,611 random sets of two or three files, 1,749,140 points. Every direction shows its own level at the number that the first file gives it, none is missing, none stands twice. A file and its copy counted differently have the same statistics in all 5,222 cases. `main` left out the directions with other numbers.
- **Shared frequencies.** 10,598 random sets of files in Hz, kHz, MHz and GHz, with neighbors closer than 1 kHz: 110,075 frequencies offered, none lost, none too many, no wrong row, against a search through all pairs. The number no longer depends on the order of the files. A file of 101 frequencies in Hz shares all 101 with its copies in kHz, MHz and GHz.
- **Azimuths in 32 bits** beside the same ones in 64 bits: all found, as in aligning.
- **"Use current Plotting setup"**, random selections: every slide shows what Plotting shows, or PPT refuses with a way out.
- **Report files.** Read: a file that another program saves during an export stays, and the page's answer about replacing goes to the export.
- Random use of the tab on Linux, no error.

Scripts: [ppt_counted.py](../../cross_review/results/second_round/scripts/ppt_counted.py), [ppt_frequencies.py](../../cross_review/results/second_round/scripts/ppt_frequencies.py), [ppt_transfer.py](../../cross_review/results/second_round/scripts/ppt_transfer.py), and `ppt_codex.py`, `ppt_codex2.py` and `ppt_codex3.py` in the same folder.

## Known limits

- Real PowerPoint isn't on the test machines. The owner's PC is the place for that.
- Elevations above about 32 degrees that one file stores in 32 bits may not match those of another one. Aligning in Plotting has the same limit.
