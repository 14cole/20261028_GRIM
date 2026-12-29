# Third round, PPT

"Closed" is a file that stores its first direction again at the end, such as 0 and 360 or -180 and 180. All four are confirmed.

## 1. Statistics of several files leave out one of the two samples at the seam (new today)

The guide says of the two samples: the first counts, the repeat fills it where it is missing, maximum and minimum use both, and GRIM warns if they differ. For one file alone that is so. Beside other files only one of the two is read, whichever is numbered like the first file.

[ppt_seam.py](scripts/ppt_seam.py) makes random sets of two or three files with the same directions, 0 to 360 or -180 to 180, closed or not. Each file must give beside the others what it gives alone:

| `main` 1fbbfe8a, 1523 files | wrong |
| --- | --- |
| Maximum | 235 |
| Mean, median, P90, share above a level | 80 to 128 each |
| Warning that the two samples differ is missing | 207 |

**Example:** A is 0 to 360 with -30 dBsm, B is -180 to 180 with -20 dBsm and 10 dBsm in the sample at 180. The highest sector maximum of B is 10 dBsm alone and this morning, and -20 dBsm now.

**Cause:** `statistics.py:148` and `repeated_look_warnings` (`plot_data.py:1137`) take one row for each shared azimuth.

## 2. Sectors start one step late when the first file is -180 to 180 (new today)

-180 to 180 first and 0 to 360 second, 1 degree steps, sectors of 30 degrees: the edges are -179, -149 ... 151, 180, and not -180, -150 ... 180 as for the first file alone. The sample at 180 moves from the first sector to the last. In the script above 317 of 601 sets have other edges than their first file.

For the same reason **Use current Plotting setup** refuses a frequency sweep at -180 ("Unavailable azimuth"), or at 360 if the active file is 0 to 360, although Plotting draws both files there ([ppt_cut_at_seam.py](scripts/ppt_cut_at_seam.py)). That was so this morning too.

**Cause:** `_with_one_seam` (`plot_data.py`) leaves the files alone as soon as they share one of the two numbers of the seam.

## 3. Frequencies left out in Plotting come back in the report (as this morning)

A has 8, 8.5, 9, 9.5 and 10 GHz, B has 8, 9 and 10; A is active and 8.5 and 9.5 are not selected. Plotting shows separate dots. After **Use current Plotting setup** the report also has A's samples at 8.5 and 9.5 GHz, joined by lines. The other way around, with all five selected, GRIM refuses and says "Select all frequencies" ([ppt_frequencies_left_out.py](scripts/ppt_frequencies_left_out.py)).

**Cause:** `workflow.py:119` compares the selection with the shared frequencies only.

## 4. A confirmed replacement overwrites what another program saved during the export (as this morning)

The guide says such a file "is kept". That holds for a new name only. With **Replace** confirmed, a file that another program saves during the export is overwritten without a word ([ppt_saved_meanwhile.py](scripts/ppt_saved_meanwhile.py), with a stand-in for PowerPoint).

**Cause:** `_publish_report` (`report.py`) doesn't look whether the file is still the one that the user agreed to replace.

## Small

Two frequencies of one file 500 Hz apart at 35 GHz both read "35 GHz" in the list and in the titles.

## Checked and right

About 4,900 random sets of one to four files (azimuth, polar, frequency and elevation curves, gaps, missing samples), about 4,700 sets with close frequencies in every order of the files, percentiles over a band, about 1,000 handovers from Plotting, 1,110 random steps in the tab with recipes, the marks of a deck after its data changed, and the time for large files.
