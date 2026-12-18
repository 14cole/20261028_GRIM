"""Single-process frequency sweep. Keep the locked runner and original solve intact.

This file appends a dispatch function to a private copy of the frozen worker.
It never changes the solver tree, product CLI or any numerical setting.
"""

import random

from config import RAW, ROOT, dump, fingerprint_inputs, norm_sha, read
from design import job, task
from timing import CONTRASTS

DEST = RAW / "sequence_driver"

DRIVER = """
def series(folder):
    import time
    import numpy as np
    proc=psutil.Process()
    dump(folder/"pid.tmp",dict(pid=proc.pid))
    (folder/"pid.tmp").rename(folder/"pid.json")
    @atexit.register
    def finish_series():
        dump(folder/"exit.json",dict(pid=proc.pid,cpu=proc.cpu_times()._asdict(),mem=proc.memory_info()._asdict()))
    j=read(folder/"job.json")["job"]
    tree=setup_job(j)
    setup(tree)
    from ghost_backend.linalg import sweep
    # During plain timings only native metadata is recorded.
    prev=(sweep.solve,sweep._sweep_qr,sweep.la.qr)
    fields=[];batches=[];backends=[];inputs=[];intervals=[]
    for freq,spec in zip(j["frequencies"],j["steps"],strict=True):
        dest=folder.parent/spec["label"]
        dest.mkdir()
        dump(dest/"job.json",dict(job=spec))
        assert spec["profile"]==j["profile"] and spec["freq"]==freq and spec["variant"]==j["variant"]
        assert prev==(sweep.solve,sweep._sweep_qr,sweep.la.qr)
        before=time.perf_counter()
        main(dest)
        after=time.perf_counter()
        if j["profile"]=="capture":
            # End exactly this frequency's test-only observation scope.
            sweep.solve,sweep._sweep_qr,sweep.la.qr=prev
        assert prev==(sweep.solve,sweep._sweep_qr,sweep.la.qr)
        a=read(dest/"worker.json")
        assert a["pid"]==proc.pid
        fields.append(np.load(dest/"fields.npy",allow_pickle=False))
        backends.append(a["backend"])
        inputs.append(read(dest/"input.json"))
        batches.extend(a["batches"])
        intervals.append(dict(freq=freq,start=before,end=after,step_s=after-before,peak=proc.memory_info().peak_wset))
        dump(folder/"intervals.json",intervals)
    dump(folder/"input.json",inputs)
    data=np.stack(fields)
    assert data.shape==(len(fields),361,2)
    dump(folder/"worker.json",dict(job=j,pid=proc.pid,backend=",".join(backends),batches=batches,field_sha=hashlib.sha256(data.tobytes()).hexdigest()))

if __name__=="__main__":
    series(Path(sys.argv[1]))
"""


def create():
    stamps = fingerprint_inputs(True)
    (DEST / "scripts").mkdir(parents=True, exist_ok=True)
    for name in stamps:
        relative = ("scripts/" if name.endswith(".py") else "") + name
        path = DEST / relative
        payload = (ROOT / relative).read_bytes()
        if name == "worker.py":
            code = payload.decode().replace("\r\n", "\n")
            assert code.count('if __name__ == "__main__":') == 1
            payload = (code.split('if __name__ == "__main__":')[0] + DRIVER).encode()
        if path.exists():
            assert path.read_bytes() == payload, name
        else:
            path.write_bytes(payload)
        if name == "worker.py":
            stamps[name] = norm_sha(path)
        assert norm_sha(path) == stamps[name]
    dump(DEST / "frozen.json", stamps)
    return stamps


def series(variant, profile, frequencies, name, **extra):
    def conf(freq):
        return task(
            f"air{freq}t4",
            f"air{freq}",
            4,
            freq,
            storage="mapped" if freq >= 7 else "split" if freq >= 5 else "memory",
        )

    steps = [job(conf(k), variant, profile, label=name + f"-F{k:02d}") for k in frequencies]
    return job(
        task("whole", "airfoil", 4),
        variant,
        profile,
        label=name,
        frequencies=frequencies,
        steps=steps,
        **extra,
    )


def plan(pilot=False):
    prefix = "pilot" if pilot else "whole"
    freqs = [1, 2] if pilot else list(range(1, 11))
    variants = ["s-auto", "w-qr"] if pilot else ["s-auto", "w-auto", "s-qr", "w-qr"]
    captures = [series(v, "capture", freqs, prefix + "-" + v) for v in variants]
    timing = []
    rng = random.Random(8428)
    for r in range(1, 2 if pilot else 5):
        cells = ["default"] if pilot else ["default", "sQR", "wQR", "fitQR"]
        rng.shuffle(cells)
        for group in cells:
            pair = prefix + "-" + group + f"-{r}"
            seq = "AB" if r % 2 else "BA"
            for side in seq:
                variant = CONTRASTS[group][int(side == "B")]
                ref = "air2t4-lu" if pilot else "air10t4-lu"
                timing.append(
                    series(
                        variant,
                        "plain",
                        freqs,
                        pair + side,
                        pair=pair,
                        contrast=group,
                        sequence=seq,
                        side=side,
                        repeat=r,
                        phase=prefix,
                        group=prefix + "-" + group,
                        capture=prefix + "-" + variant,
                        ref=ref,
                    )
                )
    return captures + timing


def make():
    create()
    folder = ROOT / "sequences"
    folder.mkdir(exist_ok=True)
    for pilot in (False, True):
        jobs = plan(pilot)
        path = folder / ("pilot.json" if pilot else "whole.json")
        if path.exists():
            assert jobs == read(path)
        else:
            dump(path, jobs)
        print(path.name, len(jobs), "processes")


if __name__ == "__main__":
    make()
