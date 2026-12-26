# Review of UPD-106 to UPD-111

UPD-106 to 110 were tested together on `main` 9d6a617a, tree `b0b9503756ff1f1eda71a109293211a8a0180e0e`, and merged as 04e52ac9.

| Update | What it does |
|---|---|
| UPD-106, Plotting | Plots of several files match azimuths by direction: 350 and -10 are one look |
| UPD-107, Plotting | Datasets keep their declared body axes and phase laws; percentiles take the right sample |
| UPD-108, GHOST | Dense, bistatic and density maps take 100,000 panels in the window; the memory check decides |
| UPD-109, Plotting | I/Q views no longer freeze at strong zoom or with almost equal runs |
| UPD-110, orchestrator | US English in Plotting's files, a decimal point only in the Waterfall cuts |
| UPD-111, orchestrator | US words instead of British ones: a checkbox is checked, not "ticked"; the last names in the code |

UPD-106 and UPD-107 answer the 14 Plotting findings of the skeptical review. All 14 were repeated on the new version and are right.

## Checks

| Check | `main` before | With the updates |
|---|---|---|
| All tests and recorded results, Linux | | 991 tests passed (43 new); 2,320 results identical, 10 changed, all expected |
| All tests, Windows | | 78 of 78 test files and 14 of 14 scripts passed; random use made 9,183 actions without an error |
| Curves of two files numbered differently (`directions.py`) | 329 right, 44 wrong | 890 right, 0 wrong; Windows 2,150 right, 0 wrong |
| Numbers read from the plots (`compare_numbers.py`) | 5 right, 21 wrong | 60 right, 0 wrong; Windows 39 right, 0 wrong |
| ISAR images of the same target numbered differently (`isar_pairs.py`) | 5 right, 29 wrong | 24 right, 0 wrong; Windows 142 right, 0 wrong |
| Random chains of 18 dataset operations (`../UPD-107/chains.py`) | 1,782 of 6,341 steps wrong | 327 of 9,332, all explained below or harmless (+jωt written as "not declared") |
| Guide circles of the I/Q views at any zoom (`../UPD-109/circles.py`) | a draw takes 6 s and more | 0.2 s at most, every dot on the exact circle |
| Words only (`../../checks/us_english.py OLD NEW --proof`) | | true for all files but `ui/image_analysis.py` (one line, on purpose) |

UPD-111 came after the others, was tested by itself on `main` 04e52ac9 (tree `de77444dbe810910c84fa4aa5e9d5376bd2b4d33`), and is merged as 6c231f85. All 991 tests and 14 scripts pass on Linux and Windows, and all 2,327 recorded results are identical. A vehicle saved by UPD-100 opens with the same parts and builds to the same result. The syntax trees of all its files are equal apart from the renamed names, the changed texts, and one line for the name that the Round button gives: "[Round 2 decimals]" instead of "[Round 2dp]" (`UPD-105/round_names.py` clicks it). Every word of the program, its guides and tests was looked up in an American and a British dictionary of 170,000 words each: of the 3,904 words that only the British one has, those are left that GRIM accepts from files of other programs or keeps in saved files. The window shows 1,919 different texts, all of them in US English.

The 10 changed results: the two plots of two grids, RF Compare over the full circle (the look at 360 is drawn as well), and percentile 28 in a PowerPoint report.

## Still open, all older than these updates

None of them blocks a merge. Those with a patch were tried with it.

1. **Merged GHOST 2-D files lose their body axes** (Plotting). Join with "Priority: first/last operand wins" or the power mean drops `complex_field_domain`. ISAR then shows a point at (0.18, 0.06) m at (-0.06, -0.18) m. Script `../UPD-107/merged_ghost_files.py`: 6 of 10 wrong; with `../UPD-107/merged_ghost_files.diff` none.
2. **ISAR with "Interp Az" typed for one side of a selection that passes the file's seam** (Plotting). A file holds -90 to -82 and 262 to 268, the grid is -90 to -82. Its image covers 0.8 m instead of 5.7 m, and a second file numbered 0 to 358 is refused. Script `split_sector.py`; with `split_sector.diff` both files give the same image.
3. **Phase Center moves the wrong way** for files that declare a mirrored law: exp(+jωt) with exp(+j2kR), or exp(-jωt) with exp(-j2kR) (Plotting). Rare. Script `../UPD-107/chains.py`.
4. **Swap El/Az** (Plotting): GHOST 2-D files still declare their body axes afterward, and swapping twice doesn't bring back axes that come from Phase Center or Range Cal, although the guide says so. Script `../UPD-107/chains.py`.
5. **The PO Solver's note** beside "Show in Plotting" says that Plotting can't show all of a run numbered -180 to 180 beside 0 to 360; with UPD-106 it can (PO Solver). Script `../UPD-102_to_104/handover.py`: 2 of 26 wrong; with `note.diff` none.
