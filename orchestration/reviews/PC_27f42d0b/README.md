# `main` 27f42d0b on the owner's Windows PC, and two points about how things look

The PC's report is [on the board](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8114535887): right in everything checked, that is the new version copied over an old folder, Assembly by hand, the PO Solver tab, PowerPoint, ISAR, and the I/Q views. Not checked: files dragged from the real Explorer onto the Assembly tab.

It named two points about how things look. Both are older than the newest updates. I repeated both.

## 1. White bars on the dark themes, depending on Windows

GRIM's dark themes color GRIM's own parts. Scroll bars, the bars between two panels, and the corner of a table are left to Qt, which draws them in the colors of Windows. The PC is set to dark, so nothing is seen there.

![Plotting on Windows 11 set to light, before and after](white_bars.jpg)

Measured on GitHub's machines with Windows 11 and Windows 10, each set to light and to dark, in all tabs and themes, 1400 x 860:

| Windows | On the three dark themes | On the Windows Classic theme |
| --- | --- | --- |
| 11, light (how Windows comes) | White: both bars in Plotting, one each in GHOST, PO Solver, Assembly and PPT, and a strip of 1259 x 29 dots beside "Geometry, Solver" in GHOST. Light gray: the corner of the dataset table. The scroll bar on the left of the PPT tab can't be seen | Right |
| 11, dark (the owner's PC) | Right, except for a gray strip (`#2d2d2d`) in the same place in GHOST | Dark: the corner of the dataset table and the strip in GHOST |
| 10, light or dark | White: the same bars, the corner and all scroll bars | Right |

Two corrections, tried on both:

1. **Tell Qt whether the theme is dark**, `QGuiApplication.styleHints().setColorScheme(...)`, wherever a theme is applied. On Windows 11, GRIM then looks the same with Windows light and dark, dot for dot, in every tab and theme. On Windows 10 it changes nothing, because Qt's style there has no dark colors.
2. **Style rules in `ui/theme.py`** for `QSplitter::handle`, `QScrollBar` and `QTableCornerButton::section`, as `classic_theme.py` has them for the first two. They correct Windows 10. On Windows 11 the strip in GHOST stays white with them alone.

With both, no odd spot is left on either, except that the strip in GHOST is gray on the dark themes and white on the classic one. Nothing colors the empty part of that tab bar (`tools/GHOST/ghost_backend/ui/app.py:38`, `setDocumentMode(True)`), so it needs a rule too. Dialogs were not looked at.

`native_colors.py` finds these spots by itself: it sets Windows to light and to dark, opens every tab in all four themes, and lists every block of a light color on a dark theme. It only runs on GitHub's Windows machines, because it changes that setting. `native_colors.py CHECKOUT OUT inner none FOLDER` changes nothing and runs anywhere.

## 2. The I/Q views of Phase Analysis: the legend lies on the points

Measured with [iq_views.py](iq_views.py), one frequency sweep of a target with three scatterers, repeated with noise of 1 percent, window 1500 x 900, plot area 946 x 427 dots:

![I/Q overlay A / B, and repeated runs with five runs](iq_legend.jpg)

| View | Plot | Covered by the legend | Points under the legend |
| --- | --- | --- | --- |
| I/Q repeated runs, 5 runs | 184 x 264 | 87 percent | 5 of 6, with the mean |
| I/Q repeated runs, 2 runs | 118 x 264 | 43 percent | 2 of 3 |
| I/Q overlay A / B | 314 x 264 | 31 percent | 97 of 210 |
| I/Q phase / delay compensation | 327 x 264 | 19 percent | 70 of 210 |
| I/Q difference A - B | 179 x 264 | 14 percent | 15 of 105 |

At 1900 x 1000 it is 4 of 6 points for five runs. The legend can be dragged away or switched off, but these views open like this. Why:

- Both axes have the same scale, so the plot is a narrow box in the middle of a wide, empty area. `_configure_legend` in `plotting/actions.py` puts every legend inside the plot at the upper right, and `iq_analysis.py` asks for "best" before that in vain.
- Each entry repeats what all of them have in common, such as "| HH | azimuth=0 deg, elevation=0 deg".
- In "I/Q repeated runs" the outermost points lie exactly on the edge, so half of each is cut off.
- When runs differ very little, Matplotlib writes an offset such as `1e-6-9.576e-1` below the plot, and here it is printed over the label "I: real field (m)". The same happens in "I/Q difference A - B" of two almost equal runs.
