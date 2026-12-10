"""Coherent subtraction of two datasets:  result = A - B  (complex, real and imaginary parts together).
No command line: edit the three paths below and run   python subtract.py

Files are CSV in the layout written by sweep_materials.py:
    frequency_ghz, VV_real, VV_imag, HH_real, HH_imag
Any column pair named <name>_real / <name>_imag is subtracted; every other column (frequency, angle...)
is a key and must match row for row between the two files.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent

FILE_A = HERE / "sweep_output" / "step" / "pec.csv"         # e.g. the stepped body
FILE_B = HERE / "sweep_output" / "clean" / "pec.csv"        # e.g. the clean body
OUTPUT = HERE / "sweep_output" / "A_minus_B.csv"
ADD_DB = True                                               # also write <name>_db = 20*log10|A - B|


def read(path):
    with open(path, newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)


def main():
    import math
    columns, a = read(FILE_A)
    columns_b, b = read(FILE_B)
    if columns != columns_b:
        raise SystemExit("The two files do not have the same columns.")
    if len(a) != len(b):
        raise SystemExit(f"The two files do not have the same number of rows ({len(a)} and {len(b)}).")
    names = [c[:-5] for c in columns if c.endswith("_real") and c[:-5] + "_imag" in columns]
    complex_columns = {n + part for n in names for part in ("_real", "_imag")}
    keys = [c for c in columns if c not in complex_columns]
    if not names:
        raise SystemExit("No <name>_real / <name>_imag column pairs found.")

    header = list(columns) + ([n + "_db" for n in names] if ADD_DB else [])
    rows = []
    for line, (ra, rb) in enumerate(zip(a, b), start=2):
        for k in keys:                                      # same frequency / angle on both sides
            same = ra[k] == rb[k]
            try:
                same = same or abs(float(ra[k]) - float(rb[k])) <= 1e-9 * max(1.0, abs(float(ra[k])))
            except ValueError:
                pass
            if not same:
                raise SystemExit(f"Line {line}: {k} differs between the files ({ra[k]} and {rb[k]}).")
        out = {k: ra[k] for k in keys}
        for n in names:
            d = complex(float(ra[n + "_real"]), float(ra[n + "_imag"])) - complex(float(rb[n + "_real"]), float(rb[n + "_imag"]))
            out[n + "_real"] = f"{d.real:.12e}"; out[n + "_imag"] = f"{d.imag:.12e}"
            if ADD_DB:
                out[n + "_db"] = f"{20 * math.log10(max(abs(d), 1e-300)):.4f}"
        rows.append(out)

    Path(OUTPUT).parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader(); writer.writerows(rows)
    print(f"{len(rows)} rows, subtracted {', '.join(names)} -> {OUTPUT}")


if __name__ == "__main__":
    main()
