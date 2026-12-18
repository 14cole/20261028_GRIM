"""Recreate an auxiliary input adapter without changing the initial measured files.

The lab runner has the identical worker, solution identity and resource checks.
Only cases.py expands the manifest. This separate input adapter keeps fingerprints
for all earlier jobs reproducible. It does not touch the git worktrees.
"""

from config import RAW, ROOT, dump, fingerprint_inputs, norm_sha

LAB = RAW / "lab"
GROUPS = ("magnetic", "nested", "bodiesHigh", "bodiesLarge")
S = "scripts"


def expanded():
    v = (ROOT / S / "cases.py").read_text(encoding="utf8")
    old = """    if case == "coatIBC":
        file = original[case]["source"]
        s, base = load_geometry_snapshot(str(bench.ROOT / file), {})
        change_mesh(s, [120, 120])"""
    new = """    if case in ("coatIBC","nested","magnetic"):
        file = original[case]["source"]
        s, base = load_geometry_snapshot(str(bench.ROOT / file), {})
        if case=="nested":
            change_mesh(s,[192,128],skew=True,core_shift=True)
        elif case=="magnetic":
            change_mesh(s,[268],skew=True)
        else:
            change_mesh(s, [120, 120])"""
    assert v.count(old) == 1
    v = v.replace(old, new)
    marker = "        s, base, opts, spec = geometry.definition(source, method)"
    assert v.count(marker) == 1
    v = v.replace(
        marker,
        """        if case in ("bodiesHigh","bodiesLarge"):
            source="bodies600"
        if case.startswith("circle"):
            source="coat"
"""
        + marker,
    )
    marker = "        assert spec == src[source]"
    assert v.count(marker) == 1
    v = v.replace(
        marker,
        marker
        + """
        if case=="bodiesHigh":
            s["dielectrics"][0][1]="40"
        if case=="bodiesLarge":
            change_mesh(s,[536,536])
        if case.startswith("circle"):
            m=int(case.split("N")[1])
            assert 32 <= m <= 2048
            if case.startswith("circleMag"):
                s["dielectrics"][0][3:5]=["1.3","-0.02"]
            s["title"]="Phase 4 coated PEC circle"
            for segment,radius in zip(s["segments"],[0.05,0.04],strict=True):
                segment["properties"][1]="1"
                # Clockwise, first and last endpoints bit-identical. No symmetry
                # shortcuts are requested or used by the solver.
                xy=[(radius*math.cos(math.pi*(1-2*i/m)),radius*math.sin(math.pi*(1-2*i/m))) for i in range(m)]
                segment["point_pairs"]=[dict(x1=x,y1=y,x2=t,y2=u) for (x,y),(t,u) in zip(xy,xy[1:]+xy[:1],strict=True)]""",
    )
    return v


def prepare():
    stamps = fingerprint_inputs(True)
    (LAB / S).mkdir(parents=True, exist_ok=True)
    for name in stamps:
        folder = S if name.endswith(".py") else "."
        dest = LAB / folder / name
        data = expanded().encode("utf8") if name == "cases.py" else (ROOT / folder / name).read_bytes()
        if dest.exists():
            assert dest.read_bytes() == data, name
        else:
            dest.write_bytes(data)
        if name == "cases.py":
            stamps[name] = norm_sha(dest)
        assert stamps[name] == norm_sha(dest)
    dump(LAB / "frozen.json", stamps)
    return stamps


def laboratory(j):
    return j["case"] in GROUPS or j["case"].startswith("circle")


if __name__ == "__main__":
    print(prepare())
