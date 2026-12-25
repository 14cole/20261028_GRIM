# UPD-089: no box of the PO Solver tab cuts its text

Commits `e5da8a71` and `035f9a0d` of the Assembly session, from `main` 0647eefb. They merge cleanly with 2de8f64a.

**State: right, and in `main` as `a5b6c0fa`.** The first commit's new test failed on Windows. The second commit changes the one number that I had asked for.

The five boxes above the plot grow with their texts at every size of the window, as I had tried in `../cut_boxes`. The session found a sixth box with the same fault, **Rays with** under the shape, and corrected its cause: Qt leaves the border that the theme Windows Classic draws around a splitter out of the splitter's least size.

| Check | Result |
|---|---|
| `../cut_boxes/look.py`: the five boxes with short and long numbers, at six widths | All right, on Linux and on Windows with real fonts at 100, 125 and 150 percent. On `main` 35 lines are wrong |
| `../cut_boxes/bounces.py`: every text of the tab with the bounces shown, in all four themes, also when the theme changes in the smallest window | All right on Linux. On `main` "2 or more bounces (8.5%)" has 143 px and needs 149. On Windows all of this update's boxes are right too. The material's box, which it doesn't touch, is one point short for "Material file…" at 125 and 150 percent, in the smallest window of the theme Windows Classic |
| All tests and probes on Linux | 82 of 82 files, 911 tests (1 new). All 2,330 recorded results are identical |
| Random use of the whole window on Windows, two times five minutes | 7,865 actions, no error |
| The new test without the correction | Fails, as it should, also with only the five boxes corrected |
| First commit, all tests and probes on Windows | 14 of 14 probes. 67 of 68 test files: **the new test fails**, also when it runs alone |
| First commit, the new test without fonts on Linux, as on a Windows computer without a screen | **Fails 8 of 8 times** |
| Both commits together with UPD-090, on Windows | 69 of 69 files, 14 of 14 probes, 9,442 random actions without an error. The tab's 37 tests also pass with real windows and fonts |
| Both commits together with UPD-090, on Linux | 83 of 83 files. Two ran past the time limit beside other programs of mine and passed alone. All 2,330 recorded results are identical |

**What the second commit changes.** `at_each_size` in the new test let Qt arrange the page four times and then measured. A changed text goes through one more box of the layout each time, and the page has its final width after the fifth. With fonts the row has room to spare, so nobody sees it. Without fonts each letter is 12 px wide, and the test measured one step too early. In the program the steps follow each other by themselves: `look.py` and `bounces.py` find no cut text without fonts either. With `range(20)` in place of `range(4)` the test passes 8 of 8 times without fonts, and still fails without the correction.

**Other texts.** `../cut_boxes/all_texts.py` measures every box, button, label and field on all pages of all tabs. In windows 1,100 px wide (Windows, real fonts) and 1,280 px wide (Linux) two more are cut: the gray line beside **+ Add part** on the Assembly tab ("Body · Wing or fin · Points or lines from a CSV"), and the column title "IBC/Resistance" in GHOST's Geometry table.
