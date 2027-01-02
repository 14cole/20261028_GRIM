"""Files that the PO Solver and Full Wave tabs read in the background, while the entries are made."""
from __future__ import annotations

import os
import threading


def native_path(path):
    """A chosen path as the rest of GRIM and the solver write it; an empty one stays empty.

    On Windows Qt writes C:/folder/file, which would count as another file than C:\\folder\\file,
    and so would folder/../file.
    """
    return os.path.abspath(path) if path else ""


def last_saved(files):
    """When each of these was saved, and its size; those that are no files are left out."""
    saved = []
    for file in files:
        try:
            found = os.stat(file)
        except OSError:
            continue
        saved.append((file, found.st_mtime_ns, found.st_size))
    return saved


class Survey:
    """Reads files in the background, while the entries are made.

    One of each kind at a time, by the lock ``_turn`` of its class: a large mesh takes a while.
    """

    outdated = False                        # whether a file was saved anew while it was read

    def __init__(self, *files):
        self.files, self.saved = files, last_saved(files)
        self.problem = ""
        self._stop = threading.Event()
        self._start(self._read, *files)

    def _start(self, work, *files):
        self._thread = threading.Thread(target=self._run, args=(work, *files), daemon=True)
        self._thread.start()

    def _run(self, work, *files):
        try:
            with self._turn:
                if not self._stop.is_set():
                    work(*files)
        except InterruptedError:
            pass
        except Exception as exc:        # shown, and raised again by the estimate itself
            self.problem = str(exc)
        self.outdated = not self.is_of(*self.files)     # here, as a drive can take long to answer

    def is_of(self, *files):
        """Whether it read these files as they are now, not as they were before a new export."""
        return self.files == files and self.saved == last_saved(files)

    def running(self):
        return self._thread.is_alive()

    def stop(self):
        self._stop.set()
