# UPD-056: a late ISAR image no longer replaces a newer plot

**The change is right.** Azimuth vs. Downrange, pressed while an ISAR image was still being computed, was replaced by that image as soon as it was ready. The window went on as if Azimuth vs. Downrange were shown.

`late_image.py` presses ISAR image, ISAR composite and Azimuth vs. Downrange in quick random order, with computations that take a random time and at times ignore that they were canceled. At the end of each round it compares the canvas, pixel by pixel, with the picture of the button pressed last:

| | Wrong picture |
|---|---|
| `main` | 6 of 25 rounds |
| with UPD-056 | **0** of 25 |
