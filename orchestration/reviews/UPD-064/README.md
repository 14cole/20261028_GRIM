# UPD-064: the list of the Linux libraries names the right commit

Commit `b9c3d7e2` of the GHOST session. It changes one line in `tools/GHOST/NATIVE_LIBRARIES_LINUX.json`: `source_commit` is `69aade1f` instead of `4f97977b`.

**State: right.** The list holds checksums of four C sources and four libraries. I compared them with the files at three places:

| Commit | Sources | Libraries |
|---|---|---|
| `69aade1f` (the new line) | all four match | all four match |
| `4f97977b` (the old line) | `far.c` is another one | not there yet |
| `main` `8622e73d` | all four match | all four match |

So the libraries that GRIM ships are built from the sources that it ships, and the list now names a commit where both can be found. No program reads this line, so no result can change. Tested together with UPD-062 (`../UPD-062`).
