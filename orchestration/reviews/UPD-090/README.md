# UPD-090: no white line at the edge of plots when Windows scales the screen

Commit `ca51d5ec` of the GHOST session, on `main` 2de8f64a. The owner approved the fix and its submission on 2026-12-25.

**State: right, and in `main` as `d13e1d60`.** It is the one line that I had tried in `../white_edges`, unchanged, plus a test.

At 125, 150 and 175 percent, plots had a white line one pixel wide at the right or bottom edge: GHOST's two plots, the shape in the PO Solver tab, three plots of Assembly, and the slide preview of the PPT tab. It is gone.

| Check | Result |
|---|---|
| The changed file against the one that I had tested | The same, byte for byte |
| `../white_edges/on_screen.py`: the edges as they are on the screen, themes Dark and Windows Classic, all tabs and pages, also while the window grows point by point | No line of another color. On `main` seven of eight kinds of plots have one |
| The same on a real Windows screen of 1920 x 1080 | No line of another color: all eight kinds of plots seen at 125 percent, six at 150, two at 175 percent, where GRIM's window is larger than this screen |
| `../white_edges/same_look.py`: 60 pictures of all tabs in all themes at 100 percent | The same point by point |
| The new test | Passes with PySide6 6.11.1 and 6.12.0, with and without fonts. Without the line it fails at the three scalings above 100 percent |
| All tests and probes, together with UPD-089 | Windows 69 of 69 files and 14 of 14 probes, 9,442 random actions without an error. Linux 83 of 83 files. All 2,330 recorded results are identical |
