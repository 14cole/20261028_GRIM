# Two display faults that the Windows session saw on `main` `8622e73d`

Reported on 2026-12-25 on issue #81 ("Windows test of `main` 8622e73d on a real screen"). Both are older than the updates of these days, and neither gives a wrong number. `low_window.py` shows both without a display, so they are not particular to Windows:

| | Steps | `main` |
|---|---|---|
| The readout line covers the plot | Window of 1280 x 673, as a maximized window has at 150 percent on a 1920 x 1080 screen. Waterfall, or RF Compare with two datasets | 35 rows of Waterfall and 13 rows of RF Compare lie under the line |
| The plot twitches while it is panned | Azimuth (Rect) or Frequency, Pan, drag slowly sideways | In 7 and 9 of 80 pictures the grabbed point is beside the mouse, by up to 8 points. The plot changes its width by up to 20 points |

Causes, as the report says: the plot may not get lower than 240 (`plot_canvas.setMinimumSize(320, 240)` in `ui/app.py`), and the layout is worked out anew for every picture, so a number that reaches beyond the right edge makes the plot narrower for a moment.

State: with the Plotting session.
