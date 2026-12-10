"""Independently score the exported complex fields saved in exported_complex_fields.npz."""
import argparse
from pathlib import Path
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fields", nargs="?", type=Path, default=Path(__file__).with_name("exported_complex_fields.npz"))
    args = parser.parse_args()
    with np.load(args.fields, allow_pickle=False) as data:
        dense, compressed = data["dense"], data["compressed"]
        incidences = np.sort([round(-180 + .31 + 360*i/37,7) for i in range(37)])
        receivers = np.sort([round(-180 + .73 + 360*i/721,7) for i in range(721)])
        np.testing.assert_array_equal(data["incidences"], incidences)
        np.testing.assert_array_equal(data["receivers"], receivers)
        np.testing.assert_array_equal(data["frequencies"], [11.75,12.25])
        np.testing.assert_array_equal(data["polarizations"], ["VV", "HH"])
        assert dense.shape == compressed.shape == (37,721,2,2)
        assert np.isfinite(dense).all() and np.isfinite(compressed).all()
        peaks = np.max(np.abs(dense),axis=(0,1))
        assert np.all(peaks > 0)
        result = np.max(np.abs(compressed-dense),axis=(0,1)) / peaks
        for f,row in zip(data["frequencies"],result):
            print(f"{f:g} GHz", ", ".join(f"{p} {v:.8g}" for p,v in zip(data["polarizations"],row)))
        assert np.all(result < 1.e-8)
        print(f"{dense.size:,} labelled complex values per solver passed the 1e-8 comparison.")


if __name__ == "__main__":
    main()
