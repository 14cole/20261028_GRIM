# A Waterfall after an ISAR image: no fault that a user can meet

The test on the owner's Windows PC reported (comment 8076038364 on issue 81): a Waterfall drawn after an ISAR image takes over the image's color scale.

`after_isar.py` draws every plot with a color scale, then an ISAR image, then the plot again, then the image again.

| How | Waterfall | Range vs. Frequency | Azimuth vs. Downrange | Delta Map |
|---|---|---|---|---|
| With GRIM's buttons | right | has no button | right | right |
| GRIM's functions called on one page (`called`) | takes over the image's scale | not tried | right | not tried |

The pages "Plots" and "ISAR" have color limits of their own, and only the page "ISAR" has buttons for images. So the image's limits never reach the Waterfall. It happens only when a script calls `_plot_isar_image()` while the page "Plots" is open. Nothing needs to change.

Limits that a person types hold on the page where they were typed, after an ISAR image too.

    ../UPD-024_to_028/run.sh CHECKOUT ../color_scale_after_isar/after_isar.py [PLOT [called]]
