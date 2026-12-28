# UPD-158: the I/Q views draw almost equal runs at once

- **Version:** `6cdbea88`, from the Plotting session. It answers [my finding](../iq_legend/README.md).

**State: right, and merged into `main` as `bd45c324`.**

## What is new

**Phase Analysis → I/Q repeated runs** and **I/Q overlay A / B** draw at once also when the runs agree to 9 digits or more, such as a file and a copy that was calculated again. Until now GRIM stood still there: 1.5 s for runs that are 1e-9 apart, 20 s at 1e-11, and more than 40 s below that.

The reason was a search for the best place of the legend inside the plot, although the legend is then moved beside it. The legend gets a fixed place now, and nothing is searched.

## Checked

| | Result |
| --- | --- |
| Runs that are 1e-3 to 1e-14 apart, and equal ([almost_equal.py](../iq_legend/almost_equal.py)) | drawn in 0.1 to 0.2 s |
| The Legend button, linked panels, a saved picture, a theme, drags of the plot and of the legend, zoom, another height, Hold | 0.8 s at most |
| 233 pictures of all I/Q views: linked or not, scalings, 1 to 6 datasets, three heights, Legend, Hold, three themes ([same_pictures.py](../iq_legend/same_pictures.py)) | not one dot differs from `main` |

## Tests

A new test draws runs that are almost equal. The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
