"""Smaller reproductions of the same P3 physical boundaries. No product or frozen source edits."""

from campaign import cells
from config import RAW, ROOT, dump, fingerprint_inputs, norm_sha
from design import audit, save, task

LADDER = RAW / "ladder"
COUNTS = (24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 116, 119)


def code():
    s = (ROOT / "scripts" / "cases.py").read_text(encoding="utf8")
    marker = '            elif case.startswith("coatN"):'
    assert s.count(marker) == 1
    return s.replace(
        marker,
        """            elif case.startswith(("coatSkewN", "coatHighN")):
                m=int(case.rsplit("N",1)[1])
                skew=case.startswith("coatSkewN")
                change_mesh(s,[m,m],skew=skew,core_shift=skew)
                if not skew:
                    s["dielectrics"][0][1]="40"
"""
        + marker,
    )


def prepare():
    tag = fingerprint_inputs(True)
    (LADDER / "scripts").mkdir(exist_ok=True, parents=True)
    for name in tag:
        relative = ("scripts/" if name.endswith(".py") else "") + name
        dest = LADDER / relative
        payload = code().encode() if name == "cases.py" else (ROOT / relative).read_bytes()
        if dest.exists():
            assert dest.read_bytes() == payload
        else:
            dest.write_bytes(payload)
        if name == "cases.py":
            tag[name] = norm_sha(dest)
        assert norm_sha(dest) == tag[name]
    dump(LADDER / "frozen.json", tag)
    return tag


def cell(kind, n, variants):
    case = f"coat{kind}N{n}"
    return audit(task(case + "P3", case, degree=3), variants)


def make():
    print("Independent adapter", prepare()["cases.py"])
    save(
        "33-coarsen",
        cells(
            cell(kind, n, ["w-off", "w-auto", "w-qr", "t-qr"])
            for n in COUNTS
            for kind in ("Skew", "High")
        ),
    )


if __name__ == "__main__":
    make()
