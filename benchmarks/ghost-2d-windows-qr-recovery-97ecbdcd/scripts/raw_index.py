"""Check or index private numerical records. Only relative names, sizes and digests travel."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "raw-sha256.csv.gz"
HEADER = ("relative_path", "bytes", "sha256")


def items(raw, requested):
    plans = {
        row["label"]
        for path in (ROOT / "plans").glob("*.json")
        for row in json.loads(path.read_text(encoding="utf8"))
    }
    assert plans and all(re.fullmatch("[A-Za-z0-9-]+", s) for s in plans)
    if requested:
        assert requested <= plans, "Use exact planned job labels"
        plans = requested
    paths = []
    for key in sorted(plans):
        folder = raw / key
        assert (folder / "done.json").is_file() != (
            folder / "rejection.json"
        ).is_file(), key
        paths.extend(folder.rglob("*"))
    if not requested:
        for group in ("tree", "diagnostics"):
            assert (raw / group).is_dir()
            paths.extend((raw / group).rglob("*"))
        paths.extend(raw / f"tests-{arm}.txt" for arm in "BQR")
    files = {}
    for path in paths:
        rel = path.relative_to(raw)
        if path.is_dir() or "scratch" in rel.parts or "__pycache__" in rel.parts:
            continue
        name = rel.as_posix()
        assert re.fullmatch("[A-Za-z0-9_./-]+", name)
        assert path.suffix in {
            ".json",
            ".jsonl",
            ".txt",
            ".csv",
            ".gz",
            ".py",
            ".npy",
            ".npz",
        }
        assert (
            path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(raw)
        )
        assert name not in files
        files[name] = path
    return sorted(files.items())


def record(item):
    name, path = item
    before = path.stat()
    with path.open("rb") as stream:
        h = hashlib.file_digest(stream, "sha256").hexdigest()
    after = path.stat()
    assert (after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns), (
        name
    )
    return (name, str(after.st_size), h)


def load(selection):
    with gzip.open(INDEX, "rt", encoding="ascii", newline="") as f:
        reader = csv.reader(f)
        assert tuple(next(reader)) == HEADER
        return [
            tuple(row)
            for row in reader
            if not selection or row[0].split("/")[0] in selection
        ]


def index(raw, write=False, jobs=None):
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    selection = set(jobs or [])
    if write:
        assert not selection and not INDEX.exists()
    files = items(raw, selection)
    with ThreadPoolExecutor(max_workers=2) as pool:
        entries = []
        for start in range(0, len(files), 512):
            entries.extend(pool.map(record, files[start : start + 512]))
    if write:
        with INDEX.open("xb") as target:
            with gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) as gz:
                with io.TextIOWrapper(gz, encoding="ascii", newline="") as out:
                    writer = csv.writer(out, lineterminator="\n")
                    writer.writerow(HEADER)
                    writer.writerows(entries)
    expected = load(selection)
    if entries != expected:
        a = {r[0]: r[1:] for r in entries}
        b = {r[0]: r[1:] for r in expected}
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        raise SystemExit(
            f"Raw file list or hashes differ. First differences {diff[:10]}"
        )
    print(len(entries), "records verified,", sum(int(v[1]) for v in entries), "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--create", action="store_true", help="Seal a new lab only")
    parser.add_argument("--jobs", nargs="+", help="Verify only the named main jobs")
    args = parser.parse_args()
    index(args.raw.resolve(), args.create, args.jobs)
