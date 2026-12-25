# White lines at the edges of plots when Windows scales

Found on the owner's Windows PC (comment 8076038364 on issue 81): at 125 and 150 percent the PO Solver's plot has a white line, one pixel wide, at the right edge.

`look.py` goes through all tabs in the theme Dark with four window sizes and looks at the outermost points of every plot. On `main` 0647eefb six of the eight kinds of plots have such a line at some sizes, at 125, 150 and 175 percent, on the right, at the bottom, or both:

| Tab | Plots |
|---|---|
| GHOST | Geometry, and the solver's plot |
| PO Solver | the shape (the result too, as seen on the PC; `look.py` opens no result) |
| Assembly | the 3D view, the comparison plot and the interference plot |

The plots of the Plotting tab have none, because `app.py:1674` gives them a transparent background.

Cause: Matplotlib fills a plot with white before it puts the picture on it. Where the size in points times the scaling is not a whole number, a line stays white.

**Remedy, tried** (`tried.diff`, one line in the style sheet of `GRIM_Backend/ui/theme.py`): all of Matplotlib's plots get the background that those of the Plotting tab have. No white line is left at 125, 150 and 175 percent. The slides of the PPT tab, which are white on purpose, stay as they are.

`same_look.py` compares pictures of all tabs and pages in all four themes with and without the line, 60 at each scaling. At 100 percent nothing changes. At 125 percent only the white lines change to the color of the theme. (The Python tab differs in both, because it shows the name of the test folder.)

    python look.py CHECKOUT [SCALE [tried]]
    python same_look.py CHECKOUT OTHER_CHECKOUT [SCALE]
