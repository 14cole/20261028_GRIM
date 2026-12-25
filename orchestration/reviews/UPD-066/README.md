# UPD-066 and UPD-067: titles of several images side by side stay apart

Commits `22d0b125` (several ISAR images and Waterfalls) and `f867fe86` (several Azimuth vs. Downrange images, and their numbers in report pictures) of the Plotting session.

**State: right.** Names that are too long for their image get smaller letters or a second line, the axis labels stand once, and in a low window the images are stacked so that they stay readable. Tested together on top of `main` `f607f83a` (tree `05a1778d`), and once more with UPD-069.

| Check | `main` | with both updates |
|---|---|---|
| `several_panels.py apart`: 70 looks at two to eight ISAR and Azimuth vs. Downrange images, short and long names, sizes from 1100 x 600 to 1920 x 1010 | titles over other texts 65 times, by up to 41 pixels, and over an image 26 times, by up to 28; labels over texts and images or out of the picture in many looks | titles over other texts 4 times, by up to 4 pixels, and over an image 7 times, by up to 16; labels in 2 looks, by up to 2 |
| the same for 60 looks at Waterfalls | nine kinds of overlap, up to 30 pixels | the title over another text 5 times, by up to 5 pixels |
| `several_panels.py after,report,memory`: the plot that is drawn next, the picture for a report, memory | | right |
| `../UPD-067/report_numbers.py`: the color of every number at the moment it is drawn into a report picture, all plots, one to eight images side by side, 100 and 150 percent | | no light number on white, on Linux and Windows |
| `title_widths.py`, `any_size.py`, `report_pictures.py`, `same_again.py` of `../UPD-062`, `low_window.py` of `../windows_two_points` | | all right |
| All tests and probes on Linux | | 70 of 70 files, 675 tests (7 new); 2,329 recorded results identical |
| All tests and probes on Windows | | 56 of 56 and 14 of 14 files; 11,431 actions by lot without an error |

What is left, small enough to merge:

- Four ISAR images in a window of 1550 x 900: a name made of very wide letters (W) reaches up to 16 pixels into the color bar of its own image.
- Three or four ISAR images in a window of 1280 x 673 get letters of 4 points. Two lines, or labels only under the lowest row, would leave room for larger ones.
- Five old images were drawn one after the other, and one of them stays in memory until the next one.
- At 150 percent, taking a report picture of two ISAR images moves the plot in the window by up to 2 pixels. `main` does the same (`../UPD-062/report_pictures.py`).

Older, not from these updates: the color scale of the first ISAR image stays for later datasets unless the ranges don't meet at all (`color_scale.py`). With a dataset 20 dB stronger, 93 percent of its image lies above the scale.

The fault that UPD-067 corrects in report pictures, light numbers on white, could not be made to appear here, not even without the correction. By reading, the correction is right.
