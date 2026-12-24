# Review of UPD-029: the FMM study's compiled part builds on Windows

Merged as 25c4c1ba. One file, `tools/GHOST/studies/fmm_backend/native.py`. Nothing in the application uses it.

The submission had not run on Windows. `gcc_off_path.py` ran there with MSYS2's gcc:

| | `main` before | UPD-029 |
|---|---|---|
| gcc's folder not on PATH, one process | does not compile, no message | builds and loads |
| gcc's folder on PATH, eight processes at once | 7 of 8 stop with "Access is denied" | 8 of 8 |
| gcc's folder not on PATH, eight processes at once | 0 of 8 | 8 of 8 |
| the study's own tests, gcc's folder not on PATH | 6 of 11 end with an error | pass |

- Nothing but the finished library stays in the folder.
- Accepting the refused replacement is right: the file name holds a hash of the source, the flags, the compiler and the machine, and a library appears under it only when it is complete and has been loaded once.
- The PATH line is the one that GHOST's own build script already uses.
- The GHOST folder alone on Windows, as after a merge into `main`: 254 tests pass.
