# UPD-091 and UPD-092: whole column titles, and the Line Expansion page hidden

Commits `a5cbf4fa` and `4ac97acd` of the GHOST session, each on `main` d13e1d60. The owner asked for both on 2026-12-25.

**State: both are right.** They are the two parts of the change that I had tried in `../column_titles`. The session also removed a helper that nothing else needed, and added a test for each part.

- **UPD-091:** on the Geometry page, "IBC/Resistance" and "N (0=auto)" are whole in windows of any width. No column is narrower than its title. In windows from 1,550 px the table looks as before.
- **UPD-092:** GHOST shows Geometry and Solver. The Line Expansion page stays in the code, and so do the parts of the backend that Assembly and the PO Solver use.

| Check | Result |
|---|---|
| `../column_titles/look.py`: every title in four themes and at all widths, also after a change of theme and with a scroll bar | All whole. On `main` it lists the cut ones |
| The header on a real Windows screen, `../column_titles/header_picture.py`, 100, 125 and 150 percent | Every title is whole on the pictures |
| `../white_edges/same_look.py`: 60 pictures of all tabs in all themes, together with the Assembly updates | Outside Assembly, only GHOST's two pages differ from `main` |
| The new tests, Windows at three scalings | Pass. They fail without the change |
| Wings and lines in Assembly, which use the kept backend | The Assembly probe's results are identical |
| All tests and probes, together with UPD-094 | Windows 72 of 72 files and 14 of 14 probes, GHOST alone 424 tests, 7,244 random actions without an error. Linux 86 of 86 files. All 2,330 recorded results are identical |
