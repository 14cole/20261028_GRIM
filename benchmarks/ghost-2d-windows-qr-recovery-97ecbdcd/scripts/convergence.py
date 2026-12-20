"""Keep grid variation separate from the algebraic comparison on each identical mesh."""

import copy
import numpy as np
from columns import fields
from config import ROOT, POL, read
from tables import read_table, write


def converge():
    data = read(ROOT / "inputs.json")["cases"]
    primary = data["coatLarge"]["snapshot"]
    matched = {}
    for s in read_table("accuracy"):
        if (
            s["mode"] != "weighted"
            or s["pol"] != "VV"
            or s["arm"] != "R"
            or s["rhs"] != "auto"
            or s["threads"] != "4"
            or s["degree"] != "1"
            or float(s["freq"]) != 1
            or s["columns"] != "361"
            or s["width"] != "256"
            or s["key"].startswith(("tiled", "wide", "tiles"))
        ):
            continue
        snap = copy.deepcopy(data[s["case"]]["snapshot"])
        if len(snap["segments"]) != 2:
            continue
        divisions = {v["properties"][1] for v in snap["segments"]}
        if len(divisions) != 1:
            continue
        for seg in snap["segments"]:
            seg["properties"][1] = "480"
        if snap != primary:
            continue
        n = int(next(iter(divisions)))
        matched[n] = s
    if 960 not in matched:
        return
    assert set(matched) == {36, 64, 96, 120, 480, 620, 640, 660, 800, 960}
    result = []
    finest = fields(matched[960]["lu"])
    denom = np.max(abs(finest), axis=0)
    assert denom.min() > 0
    for divisions, s in sorted(matched.items()):
        lu = fields(s["lu"])
        x = fields(s["run"])
        assert x.shape == lu.shape == finest.shape == (361, 2)
        for ip, pol in enumerate(POL):
            gap = abs(lu[:, ip] - finest[:, ip]) / denom[ip]
            gap2 = abs(x[:, ip] - finest[:, ip]) / denom[ip]
            discrete = abs(x[:, ip] - lu[:, ip]) / max(abs(lu[:, ip]))
            result.append(
                dict(
                    case=s["case"],
                    divisions=divisions,
                    dofs=s["n"],
                    run=s["run"],
                    lu=s["lu"],
                    fine=matched[960]["lu"],
                    pol=pol,
                    backend=s["backend"],
                    same_mesh_max=discrete.max(),
                    dense_gap=gap.max(),
                    dense_worst=int(gap.argmax()),
                    candidate_gap=gap2.max(),
                    dense_relative_l2=np.linalg.norm(lu[:, ip] - finest[:, ip])
                    / np.linalg.norm(finest[:, ip]),
                )
            )
    write("mesh_study", result)
    print(len(result), "channel comparisons to finest finite P1 mesh")


if __name__ == "__main__":
    converge()
