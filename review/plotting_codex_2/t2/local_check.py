"""Check the run_local_monostatic driver at midband with its adaptive defaults."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np


def check(out, direct):
    from ghost_backend import run_local_monostatic as local
    from ghost_backend.runs.local_twod_driver import run
    from ghost_backend.assembly.fields import _load_grim
    opn, frd = out/"OPN", out/"FRD"
    opn.mkdir()
    frd.mkdir()
    for folder, strips in [(frd,[(-3,3)]), (opn,[(-3,-.5),(.5,3)])]:
        text = "Title: synthetic sheet\n"
        for i, (a,b) in enumerate(strips):
            text += (f"Segment: Sheet{i} 1\nproperties: 1 {round((b-a)*16)} 1 0 0\n"
                     f"{a} 0 {b} 0\n")
        text += "IBCS_Resistances:\n1 constant 50 0 50 0\nDielectrics:\n"
        (folder/f"{folder.name}_sheet.geo").write_text(text)
    params = dict(vars(local), FRD_DIR=str(frd), OPN_DIR=str(opn), OUTPUT_DIR=str(out/"runs"),
                  FREQUENCIES_GHZ=[1.2], AZIMUTHS_DEG=[85., 90., 95.], WORKERS=1, PLANNING_WORKERS=1)
    run(params, local.__file__)
    values = {}
    for path in (out/"runs").rglob("*.grim"):
        data = _load_grim(str(path))
        values[path.parent.name] = data["_amp"][1,0,0,::-1]
    actual = values["OPN"] - values["FRD"]
    print("Local adaptive vs fixed 1.2 GHz, HH VV, dB", 20*np.log10(abs(actual/direct)))


if __name__ == "__main__":
    from chain import section
    with TemporaryDirectory() as folder:
        base = Path(folder)
        results = [section(base, g, freq=[1.2])[0][:,0] for g in [0,1]]
        check(base, results[1]-results[0])
