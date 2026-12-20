"""Seal the portable local evidence. Raw arrays and operating-system logs remain in the lab."""

import argparse
import gzip
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BAD = re.compile(
    rb"(?i)([a-z]:[\\/]+users[\\/]+[^\\/\s]+|[\\/]home[\\/][^\\/\s]+[\\/]|(?:gh[pousr]_|github_pat_)[a-z0-9_]{24,}|-----BEGIN [^-\n]*PRIVATE KEY-----|https?://[^/ \s:@]+:[^/ \s]+@)"
)
SUFFIX = {
    ".csv",
    ".gz",
    ".json",
    ".py",
    ".txt",
    ".md",
    ".cjs",
    ".html",
    ".patch",
    ".geo",
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def inspect():
    files = []
    for p in sorted(ROOT.rglob("*")):
        if p.is_dir():
            continue
        assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT)
        if p == ROOT / "SHA256SUMS.txt":
            continue
        assert (
            p.suffix in SUFFIX
            and "__pycache__" not in p.parts
            and not any(a.startswith(".") for a in p.relative_to(ROOT).parts)
        ), p.name
        assert p.stat().st_size < 100 * 2**20
        if p.suffix == ".gz":
            assert p.name.endswith(".csv.gz")
        carry = b""
        with (gzip.open if p.suffix == ".gz" else open)(p, "rb") as f:
            for block in iter(lambda: f.read(2**20), b""):
                data = carry + block
                assert b"\x00" not in data and not BAD.search(data), p.relative_to(ROOT)
                carry = data[-384:]
        files.append((p.relative_to(ROOT).as_posix(), digest(p)))
    return files


def seal(dest):
    assert not dest.is_relative_to(ROOT) and dest.suffix == ".zip"
    assert not dest.exists() and not dest.with_suffix(".zip.sha256").exists()
    listing = inspect()
    text = "".join(v + "  " + name + "\n" for name, v in listing)
    path = ROOT / "SHA256SUMS.txt"
    if path.exists():
        assert path.read_text(encoding="utf8") == text
    else:
        path.write_text(text, encoding="utf8", newline="\n")
    subprocess.check_call([sys.executable, "-B", str(ROOT / "scripts/offline.py")])
    listing.append(("SHA256SUMS.txt", digest(path)))
    with zipfile.ZipFile(
        dest, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as f:
        for name, h in listing:
            assert h == digest(ROOT / name)
            info = zipfile.ZipInfo(
                filename=ROOT.name + "/" + name, date_time=(2026, 12, 19, 0, 0, 0)
            )
            info.compress_type = (
                zipfile.ZIP_STORED if name.endswith(".gz") else zipfile.ZIP_DEFLATED
            )
            f.writestr(info, (ROOT / name).read_bytes())
    with zipfile.ZipFile(dest) as z:
        assert len(z.namelist()) == len(listing)
        for name, h in listing:
            assert hashlib.sha256(z.read(ROOT.name + "/" + name)).hexdigest() == h
    checksum = digest(dest)
    dest.with_suffix(".zip.sha256").write_text(
        checksum + "  " + dest.name + "\n", encoding="ascii", newline="\n"
    )
    print(
        len(listing),
        "portable entries verified",
        dest.stat().st_size,
        "bytes",
        checksum,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    p = argparse.ArgumentParser()
    p.add_argument("zip_path", type=Path, nargs="?")
    args = p.parse_args()
    if args.zip_path:
        seal(args.zip_path.resolve())
    else:
        print(len(inspect()), "portable files checked")
