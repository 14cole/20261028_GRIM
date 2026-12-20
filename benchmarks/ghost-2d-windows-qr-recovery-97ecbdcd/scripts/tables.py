"""Deterministic portable tables for the evidence package."""

import csv
import gzip
import io
import json
import math
from contextlib import contextmanager
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "results"


@contextmanager
def file(path, write=False):
    if path.name.endswith(".gz"):
        with path.open("wb" if write else "rb") as g:
            with gzip.GzipFile(
                filename="", fileobj=g, mode="wb" if write else "rb", compresslevel=5, mtime=0
            ) as z:
                with io.TextIOWrapper(z, encoding="utf8", newline="") as fp:
                    yield fp
    else:
        with path.open("w" if write else "r", encoding="utf8", newline="") as fp:
            yield fp


def clean(value):
    if isinstance(value, (list, dict, tuple)):
        return json.dumps(value, allow_nan=False, separators=(",", ":"), sort_keys=True)
    if isinstance(value, float):
        assert math.isfinite(value)
    if isinstance(value, str):
        assert "users\\" not in value.lower().replace("/", "\\"), value[:100]
    return value


def write(name, rows, base=OUT, zipped=False, columns=None):
    path = base / (name + (".csv.gz" if zipped else ".csv"))
    path.parent.mkdir(exist_ok=True, parents=True)
    if columns is None:
        assert isinstance(rows, list)
        columns = list(dict.fromkeys(k for r in rows for k in r))
    if not columns:
        return
    with file(path, True) as fp:
        writer = csv.DictWriter(fp, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: clean(v) for k, v in row.items()})


def read_table(name, base=OUT):
    path = base / (name + ".csv")
    if not path.exists():
        path = base / (name + ".csv.gz")
    with file(path) as fp:
        yield from csv.DictReader(fp)
