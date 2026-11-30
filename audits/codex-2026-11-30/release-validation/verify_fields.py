"""Recompute the cross-platform comparisons from the raw exported complex fields."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
LIMIT = 1e-8


def compare(left, right, expected_frequency, expected_angles):
    with np.load(left, allow_pickle=False) as a, np.load(right, allow_pickle=False) as b:
        for export in (a, b):
            np.testing.assert_array_equal(export["polarizations"], ["VV", "HH"])
            np.testing.assert_array_equal(export["frequencies"], [expected_frequency])
            np.testing.assert_array_equal(export["azimuths"], expected_angles)
            np.testing.assert_array_equal(export["elevations"], [0.0])
        linux = a["rcs_complex"]
        windows = b["rcs_complex"]
        assert windows.shape == linux.shape == (180, 1, 1, 2)
        for field in (linux, windows):
            assert np.iscomplexobj(field) and np.isfinite(field).all()
        peak = np.max(np.abs(linux), axis=(0, 1, 2))
        assert np.all(peak > 0)
        delta = np.max(np.abs(windows-linux), axis=(0, 1, 2)) / peak
        assert np.all(delta <= LIMIT), (left, right, delta)
        return {"TE": float(delta[0]), "TM": float(delta[1])}


if __name__ == "__main__":
    answer = {}
    for name, folder, notch_folder in (("first", ROOT/"hosted", "native-notch"),
                                       ("desktop_kit", ROOT/"hosted/desktop-kit-run", "notch")):
        run = {"notch": compare(ROOT/"gui/notch.grim", folder/notch_folder/"notch.grim",
                                2.5, np.arange(0, 360, 2))}
        for frequency in (5, 15):
            case = f"airfoil{frequency}"
            run[case] = compare(ROOT/"bench/results"/case/"airfoil.grim",
                                folder/case/"airfoil.grim", frequency, np.arange(-90, 90))
        answer[name] = run
    print(json.dumps(answer, indent=2))
