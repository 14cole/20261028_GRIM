"""Compare the retained D1.1 shape with the on-demand rebuild in fresh processes."""

import csv
import gc
import os
import subprocess
import sys
import weakref
from pathlib import Path
from time import perf_counter

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ["D12_TMP"])


def box(path, n):
    """8 by 4 by 2 inches, n by n cells per face, two outward triangles per cell."""
    dtype = np.dtype([("normal", "<3f4"), ("t", "<9f4"), ("tag", "<u2")])
    block = np.zeros(2 * n * n, dtype=dtype)
    ii, jj = np.indices((n, n)).reshape(2, -1)
    with path.open("wb") as f:
        f.write(bytes(80) + (12 * n * n).to_bytes(4, "little"))
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for sign in (-1, 1):
                block["normal"][:] = 0
                block["normal"][:, axis] = sign
                t = block["t"].reshape(n * n, 2, 3, 3)
                t[:, :, :, axis] = 0.5 * sign
                for k, corner in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
                    for face, indices in enumerate(((0, 1, 2), (0, 2, 3))):
                        if k in indices:
                            j = indices.index(k) if sign == 1 else 2 - indices.index(k)
                            t[:, face, j, u] = (ii + corner[0]) / n - 0.5
                            t[:, face, j, v] = (jj + corner[1]) / n - 0.5
                t *= [8, 4, 2]
                block.tofile(f)


def arrays(shape):
    # Count each owning buffer once. The weak references do not keep any alive.
    refs = {}

    def inspect(obj):
        if isinstance(obj, np.ndarray):
            while isinstance(obj.base, np.ndarray):
                obj = obj.base
            refs[id(obj)] = (weakref.ref(obj), obj.nbytes)
        elif isinstance(obj, (tuple, list, dict)):
            for value in obj.values() if isinstance(obj, dict) else obj:
                inspect(value)

    inspect(vars(shape))
    return list(refs.values())


def mem():
    gc.collect()
    values = {
        line.split(":")[0]: int(line.split()[1]) * 1024
        for line in Path("/proc/self/status").read_text().splitlines()
        if line.startswith(("VmRSS:", "VmHWM:"))
    }
    return values["VmRSS"], values["VmHWM"]


def trial(mode, n):
    from GRIM_Backend.po.calculation.full_wave import Plan
    from GRIM_Backend.po.workspace import MeshSurvey

    if mode == "retain":

        class Base(MeshSurvey):
            def _try_looks(self):
                pass  # D1.1 retained this until the next PO request.
    else:
        from priority_survey import SelectedSurvey as Base

    class Observed(Base):
        def _try_looks(self):
            self.refs = arrays(self._shape)
            self.weak = weakref.ref(self._shape)
            super()._try_looks()

    def wait(survey):
        survey._thread.join(420)
        assert not survey.running() and not survey.problem, survey.problem

    initial, _ = mem()
    t = perf_counter()
    survey = Observed(
        str(ROOT / f"box{n}.stl"), **({"full": True} if mode == "release" else {})
    )
    wait(survey)
    assert survey.full_size and survey.count == 12 * n * n and not survey.open_parts, (
        survey.no_full_wave
    )
    read = perf_counter() - t
    after, peak_read = mem()
    plan = Plan(survey.full_size, [1.0], 181, scale=0.0254)
    freq, side = plan.largest()
    key = side / 0.0254, freq * 0.0254
    survey.ask_full_wave(*key)
    wait(survey)
    faces, speed = survey.full_trials[key]
    plan.counted(faces, side)
    assert speed.pair > 0 and not survey.speeds
    rss, peak = mem()
    retained = sum(b for r, b in survey.refs if r() is not None)
    total = sum(b for r, b in survey.refs)
    assert (survey.weak() is None) == (mode == "release")
    # The old mesh loses its last UI owner when a replacement is selected.
    old = weakref.ref(survey)
    survey.stop()
    del survey
    end, _ = mem()
    assert old() is None
    return [
        mode,
        n,
        12 * n * n,
        round(read, 4),
        faces,
        round(plan.bytes()),
        total,
        retained,
        initial,
        after,
        peak_read,
        rss,
        peak,
        end,
    ]


def save(rows):
    assert len(rows) == 6
    for before, after in zip(rows[::2], rows[1::2], strict=True):
        assert before[0] == "retain" and after[0] == "release"
        assert before[1:3] == after[1:3] and before[4:7] == after[4:7]
        assert int(before[6]) == int(before[7]) > 0 and int(after[7]) == 0
    with (HERE / "data/priority/memory.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "mode",
                "n",
                "input_faces",
                "read_s",
                "remeshed_faces",
                "planned_bytes",
                "shape_buffer_bytes",
                "live_buffer_bytes",
                "initial_rss",
                "read_rss",
                "peak_through_read",
                "ready_rss",
                "peak_through_ready",
                "after_drop_rss",
            ]
        )
        w.writerows(rows)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(",".join(map(str, trial(sys.argv[1], int(sys.argv[2])))))
    else:
        rows = []
        for n in [64, 128, 256]:
            box(ROOT / f"box{n}.stl", n)
            for mode in ["retain", "release"]:
                row = (
                    subprocess.check_output(
                        [sys.executable, __file__, mode, str(n)], text=True, timeout=920
                    )
                    .strip()
                    .splitlines()[-1]
                )
                print(row, flush=True)
                rows.append(row.split(","))
            assert rows[-1][4:7] == rows[-2][4:7]
        save(rows)
