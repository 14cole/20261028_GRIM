"""Run standalone diagnostics in separate processes. Never alter either solver tree."""

from pathlib import Path
import argparse
import datetime
import msvcrt
import os
import subprocess
import sys
import time

from config import RAW, ROOT, TREES, check, dump, environment, read, sha

SCRIPTS = Path(__file__).resolve().parent


def launch(name, args, arm="R", threads=1, tag=""):
    assert name in {
        "stress_qr",
        "stress_tile",
        "stress_recovery",
        "tile_equations",
        "real_replay",
        "row_diagnostics",
        "field_split",
        "reference_probe",
        "reference_edges",
    }
    key = tag or "-".join([name.replace("_", "-"), arm, str(threads), *args])
    assert key.replace("-", "").isalnum()
    out = RAW / "diagnostics" / key
    base = check(TREES[arm])
    env = environment(dict(arm=arm, threads=threads, mode="standard"))
    script = SCRIPTS / (name + ".py")
    signature = dict(name=name, arm=arm, threads=threads, args=args, script=sha(script))
    if (out / "completed.json").exists():
        assert (
            read(out / "completed.json")["signature"] == signature
            and (out / "result.json").is_file()
        )
        return
    assert not out.exists(), key
    out.mkdir(parents=True)
    temp = out / "scratch"
    temp.mkdir()
    dump(out / "args.json", signature)
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), RF_DIAGNOSTIC=str(out))
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t = time.perf_counter()
    print(start, key, flush=True)
    with (out / "out.txt").open("wb") as o, (out / "err.txt").open("wb") as err:
        status = subprocess.run(
            [sys.executable, "-B", str(script), *args],
            env=env,
            cwd=base / "tools" / "GHOST" / "ghost_backend",
            stdout=o,
            stderr=err,
        )
    wall = time.perf_counter() - t
    check(base)
    if status.returncode:
        print((out / "err.txt").read_text(encoding="utf8")[-1200:], flush=True)
        status.check_returncode()
    assert (out / "result.json").is_file() and sha(script) == signature["script"]
    summary = dict(
        signature=signature,
        start=start,
        wall_s=wall,
        result_sha256=sha(out / "result.json"),
        leftovers=[x.name for x in temp.rglob("*") if x.is_file()],
    )
    dump(out / "completed.json", summary)
    dest = ROOT / "results" / "diagnostics"
    dest.mkdir(exist_ok=True, parents=True)
    dump(dest / (key + ".json"), dict(**summary, results=read(out / "result.json")))
    print(f"{key} {wall:.3f}s completed", flush=True)


def context():
    from config import setup

    out = Path(os.environ["RF_DIAGNOSTIC"])
    job = read(out / "args.json")
    assert job["arm"] == (
        "B"
        if job["name"] in ("field_split", "reference_probe", "reference_edges")
        else "R"
    ) and job["threads"] in (1, 4)
    tree = check(TREES[job["arm"]])
    base = setup(tree)
    assert base / "ghost_backend" == Path.cwd()
    return out, job


def main():
    p = argparse.ArgumentParser()
    p.add_argument("test")
    p.add_argument("arguments", nargs="*")
    p.add_argument("--threads", type=int, nargs="+", default=[1])
    p.add_argument("--tag", default="")
    x = p.parse_args()
    assert len(x.threads) == 1 or not x.tag
    with (RAW / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for t in x.threads:
            launch(
                x.test,
                x.arguments,
                arm="B"
                if x.test in ("field_split", "reference_probe", "reference_edges")
                else "R",
                threads=t,
                tag=x.tag,
            )


if __name__ == "__main__":
    main()
