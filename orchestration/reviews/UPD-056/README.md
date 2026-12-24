# UPD-056: a late ISAR image no longer replaces a newer plot

**Right, merged on 2026-12-24.** Azimuth vs. Downrange, pressed while an ISAR image was still being computed, was replaced by that image as soon as it was ready. The window went on as if Azimuth vs. Downrange were shown.

`late_image.py` presses ISAR image, ISAR composite and Azimuth vs. Downrange in quick random order, with computations that take a random time and at times ignore that they were canceled. At the end of each round it compares the canvas, pixel by pixel, with the picture of the button pressed last:

| | Wrong picture |
|---|---|
| `main` | 6 of 25 rounds |
| with UPD-056 | **0** of 25, and of 40 on Windows |

All tests and area checks pass on Linux and Windows, none of 2,329 recorded results changed, and 10 minutes of random use on Windows (16,413 actions) gave no error.
