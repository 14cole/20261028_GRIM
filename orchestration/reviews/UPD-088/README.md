# UPD-088: the tool icons above plots can be seen on dark themes

Commit `32a2eaec` of the GHOST session, on `main` 0647eefb. The owner approved the fix and its submission on 2026-12-25.

**State: right.** It is the one line that I had tried in `../toolbar_icons`, unchanged, plus a test.

In the themes Colorful, Dark and Neutral Dark the icons above the plot on GHOST's Geometry page, and in ISAR's window that compares two images, were black on dark. They are white now. The light theme stays as it was.

| Check | Result |
|---|---|
| The changed file against the one that I had tested | The same, byte for byte |
| `../toolbar_icons/look.py`: contrast of every icon in every theme | None below 3, on Linux and on Windows. On `main` 15 of 52 tool bars were wrong |
| The new test | Passes with PySide6 6.11.1 and 6.12.0. Without the line it fails 24 times |
| All tests and probes, together with UPD-087 | Linux 82 of 82 files, Windows 68 of 68 and 14 of 14. All 2,330 recorded results are identical |
| Random use of the whole window on Windows, two times five minutes | 6,865 actions, no error |
