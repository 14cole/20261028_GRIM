# GHOST: a cut column title, and a page to hide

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

## Line Expansion page: hidden

Its first column, "Section .geo", has the same fault. In a window 1,280 px wide it is 36 px wide, so no name of a file can be read. The owner decided on 2026-12-25 to hide the page for now, because it has never been used, and to keep the backend that other tools use.

**The backend stays.** `ghost_backend/assembly/line_expansion.py` and `expand_wing_sections.py` are used by the Assembly tab (features on lines, wings) and by the PO solver. Assembly's **Wing or fin** offers wings from 2-D sections with the same calculation.

**Tried (`tried.diff`):** one line in `ghost_backend/ui/app.py` hides the page. GHOST then shows Geometry and Solver, Ctrl+Tab skips the hidden page, and the window closes as before. The page itself stays in the code with its three tests, so that it can be shown again.

## Checks of the tried change

`look.py` in the themes Colorful, Dark, Neutral Dark and Windows Classic prints "ALL TITLES WHOLE" and the pages Geometry and Solver. On `main` it lists the cut titles. Pictures at 992 and 1,280 px looked at. GHOST's tests of its window pass. The session submitted the change as UPD-091 and UPD-092. The full tests and Windows are in `../UPD-091`.
