"""Dedicated, untimed diagnostic. Record function locations only, never local variables."""

from pathlib import Path
import json
import sys
import threading
import time

import worker


def sample(folder, stop):
    own = threading.get_ident()
    with (folder / "stacks.jsonl").open("x", encoding="utf8") as f:
        while not stop.wait(0.100):
            row = dict(clock=time.perf_counter(), cpu=time.process_time(), stacks=[])
            names = {t.ident: t.name for t in threading.enumerate()}
            for tid, frame in sys._current_frames().items():
                if tid == own:
                    continue
                stack = []
                while frame is not None:
                    c = frame.f_code
                    stack.append([Path(c.co_filename).name, c.co_name, frame.f_lineno])
                    frame = frame.f_back
                row["stacks"].append(dict(name=names.get(tid, "unnamed"), calls=stack))
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()


if __name__ == "__main__":
    path = Path(sys.argv[1])
    flag = threading.Event()
    tracer = threading.Thread(
        target=sample, args=(path, flag), name="stack_observer", daemon=True
    )
    tracer.start()
    try:
        worker.main(path)
    finally:
        flag.set()
        tracer.join()
