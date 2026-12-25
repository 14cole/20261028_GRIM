# Column titles that are cut in GHOST's tables

Found with `../cut_boxes/all_texts.py` on `main` d13e1d60, measured with `look.py`. The owner asked on 2026-12-25 to pass the fix for "IBC/Resistance" to the GHOST session.

## Geometry page: "IBC/Resistance"

All six columns of the table of segments have the same width, and the longest title doesn't fit. The table takes about half of the window.

| Window | "IBC/Resistance" has, of 106 to 110 px | "N (0=auto)" has, of 80 to 84 px |
|---|---|---|
| smallest, 992 to 1,039 px wide | 72 to 77 | 73 to 77 |
| 1,100 px | 79 to 81 | 79 to 81 |
| 1,280 px, a full screen at 150 percent | 94 to 96 | whole |
| 1,366 px | 101 to 103 | whole |
| 1,550 px and wider | whole | whole |

**Tried (`tried.diff`):** the columns keep equal widths, except that none is narrower than its title. All titles are whole in all four themes and at all of these widths, also after a change of theme and with more rows than the table can show. In windows from 1,550 px the table looks as before. In narrower ones the other columns give up the difference: at 1,280 px 2 px each, in the smallest window up to 17 px.

Two simpler ways are not enough. Giving "N" and "IBC/Resistance" the width of their contents and letting the other four share the rest cuts "pos_mat" and "neg_mat" by up to 9 px in the smallest window. A common least width for all columns makes the table scroll sideways.

## Line Expansion page: "Section .geo"

Twelve columns of numbers take 100 px each, and the first column gets the rest. In a window 1,280 px wide that is 36 px: no name of a file can be read, and the table scrolls sideways.

**Tried (`tried.diff`):** the columns of numbers take the width of their contents. The first column then has 407 px in a window 1,280 px wide and 227 px in one 1,100 px wide, all titles are whole, and nothing scrolls sideways.

## Checks of the tried change

`look.py` in the themes Colorful, Dark, Neutral Dark and Windows Classic; pictures at 992 and 1,280 px looked at; GHOST's tests of its window (`test_gui_jobs`, `test_twod_geometries`) pass. Not run yet: the full tests and Windows. They follow with the update.
