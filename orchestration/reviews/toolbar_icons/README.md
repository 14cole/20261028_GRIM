# Tool icons that can hardly be seen on dark themes

![Before (above the yellow line) and after, in Colorful, Dark, Neutral Dark and Windows Classic: GHOST's Geometry page at the left, the image comparison at the right](before_and_after.png)

The tool icons above the plot are black on dark in three of the four themes. This is older than the updates on this board. It concerns:

- GHOST, page Geometry
- Plotting, ISAR: the window that compares two images

GHOST's Solver page, FREDDY and Assembly are right. The same happens in the window "Engineering Analysis" (`engineering_analysis.py`), which GRIM no longer opens.

## Cause

Matplotlib picks white or black icons by the tool bar's background color. GRIM's style sets no background for tool bars, so Matplotlib finds the light gray of the system.

## Remedy, tried

One line in `GRIM_Backend/ui/theme.py` ([`tried.diff`](tried.diff)). It corrects all of them at once, also when the theme is changed while GRIM is open, and the light theme stays as it is. The code in GHOST's Solver page that does the same for its own tool bar can stay.

`look.py CHECKOUT` measures the contrast of the icons in every theme:

| | `main` | With the line |
| --- | --- | --- |
| Dark | 1.1 | 18.7 |
| Colorful | 1.2 | 17.5 |
| Neutral Dark | 1.4 | 14.7 |
| Windows Classic | 13.7 | 13.7 |

1 is invisible. The usual rules for readable screens ask for at least 3.
