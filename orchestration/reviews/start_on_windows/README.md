# GRIM doesn't start while a small file of pywin32 is damaged

- **Found by:** a check on Windows that started three programs at the same moment.
- **Version:** `main` a0f7670f, and older ones. It is in no open update.

**State: confirmed on Windows, a tried correction is there. It goes to the PPT session.**

## What happens

pywin32, the library that talks to PowerPoint, keeps a small file in the temporary folder:
`%TEMP%\gen_py\3.11\dicts.dat`. While that file is empty or damaged, `import win32com.client` ends in `EOFError` or `ValueError`.
`reports/report.py` and `reports/image_imprinter.py` import it when GRIM starts and only expect `ImportError`. So **GRIM doesn't start at
all**, also for somebody who never exports to PowerPoint, and it stays that way until the file is deleted by hand.

This is rare: a power cut or a full disk while the file is written, or two programs that write it at the same moment.

| [`damaged_cache.py`](damaged_cache.py) on Windows (windows-2022) | `main` | With the tried correction |
|---|---|---|
| the file as pywin32 wrote it | starts | starts |
| the file is empty | **does not start**, `EOFError` | starts, pywin32 works |
| half of the file | **does not start**, `EOFError` | starts, pywin32 works |
| something else in the file | **does not start**, `ValueError` | starts, pywin32 works |
| six GRIMs started together without the file | all start | all start |

## A tried correction

[`proposed.diff`](proposed.diff): one function `load_pywin32` for both places. When the import fails because of that file, it removes the
file and tries again, as pywin32 writes a new one when there is none. If pywin32 cannot be loaded even then, GRIM starts without PowerPoint,
as on Linux.
