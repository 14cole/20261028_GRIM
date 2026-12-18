"""Generate frozen inputs from Phase 2 with explicit supplemental cases."""

import math

from config import PRIOR, ROOT, read, sha


def change_mesh(s, counts, skew=False, core_shift=False):
    assert len(counts) == len(s["segments"])
    for j, (seg, v) in enumerate(zip(s["segments"], counts, strict=True)):
        seg["properties"][1] = str(v)
        for pair in seg["point_pairs"]:
            for i in ("1", "2"):
                x, y = pair["x" + i], pair["y" + i]
                if skew:
                    x, y = 0.96 * x + 0.15 * y - 2.1 * x * y, y + 0.08 * x + 0.86 * x * y
                if core_shift and j == 1:
                    x, y = x + 0.003, y - 0.002
                pair["x" + i], pair["y" + i] = x, y


def angles(j):
    name = j["order"]
    v = list(range(361))
    if name == "grid":
        pass
    elif name == "reverse":
        v.reverse()
    elif name == "stride":
        v = [i * 101 % 361 for i in v]
    elif name == "rotate":
        v = v[105:] + v[:105]
    elif name == "offset":
        v = [x + 0.375 for x in v]
    elif name.startswith("prefix"):
        v = v[: int(name[6:])]
    elif name.startswith("start"):
        start, size = map(int, name[5:].split("x"))
        v = v[start : start + size]
    else:
        raise ValueError(name)
    assert len(v) == len(set(v)) and v
    return v


def definition(j):
    import geometry
    import scripts.benchmark_twod_asymmetric as bench
    from ghost_backend.execution.options import validate_options
    from ghost_backend.runs.inputs import load_geometry_snapshot

    case = j["case"]
    dense = j["profile"] == "lu"
    method = "dense" if dense else "compressed"
    src = read(PRIOR / "results" / "geometry.json")
    original = read(ROOT / "snapshots.json")
    if case in ("coatIBC","nested","magnetic"):
        file = original[case]["source"]
        s, base = load_geometry_snapshot(str(bench.ROOT / file), {})
        if case=="nested":
            change_mesh(s,[192,128],skew=True,core_shift=True)
        elif case=="magnetic":
            change_mesh(s,[268],skew=True)
        else:
            change_mesh(s, [120, 120])
        opts = dict(mesh_strategy="global")
        spec = dict(source=file, source_sha256=sha(bench.ROOT / file), units="meters")
    else:
        source = "coat" if case.startswith("coat") else case
        if case in ("bodiesHigh","bodiesLarge"):
            source="bodies600"
        if case.startswith("circle"):
            source="coat"
        s, base, opts, spec = geometry.definition(source, method)
        assert spec == src[source]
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
                segment["point_pairs"]=[dict(x1=x,y1=y,x2=t,y2=u) for (x,y),(t,u) in zip(xy,xy[1:]+xy[:1],strict=True)]
        if case.startswith("coat"):
            assert [z["properties"][1] for z in s["segments"]] == ["120", "120"]
            if case == "coatLarge":
                change_mesh(s, [480, 480])
            elif case == "coatSkew":
                change_mesh(s, [120, 120], skew=True, core_shift=True)
            elif case == "coatMag":
                s["dielectrics"][0][3:5] = ["1.3", "-0.02"]
            elif case == "coatHigh":
                s["dielectrics"][0][1] = "40"
            elif case in ("coatSkewHigh", "coatOffset", "coatMixed"):
                n = {"coatSkewHigh": 160, "coatOffset": 210, "coatMixed": 180}[case]
                change_mesh(s, [n, n - 24], skew=True, core_shift=True)
                if case == "coatSkewHigh":
                    s["dielectrics"][0][1:5] = ["55", "-0.55", "1.2", "-0.04"]
                if case == "coatMixed":
                    s["dielectrics"][0][1:5] = ["18", "-1.2", "2.8", "-0.3"]
                if case == "coatOffset":
                    for seg in s["segments"]:
                        for pair in seg["point_pairs"]:
                            for i in ("1", "2"):
                                u, v = pair["x" + i], pair["y" + i]
                                a = math.radians(29.0)
                                pair["x" + i] = math.cos(a) * u - math.sin(a) * v + 0.011
                                pair["y" + i] = math.sin(a) * u + math.cos(a) * v - 0.006
            elif case.startswith("coatN"):
                n = int(case[5:])
                change_mesh(s, [n, n])
            else:
                assert case == "coat", case
        if case.startswith("air"):
            assert float(j["freq"]) == spec["frequency"]
    digest = geometry.digest({k: v for k, v in s.items() if k != "source_path"})
    if case in original:
        assert digest == original[case]["snapshot_sha256"]
        assert spec["source_sha256"] == original[case]["source_sha256"]
    if case in src:
        assert digest == src[case]["snapshot_sha256"]
    width = min(j["width"], 256)
    n = j["threads"]
    opts = validate_options(
        dict(
            opts,
            basis_order=j["degree"],
            assembly_threads=n,
            blas_threads=n,
            angle_batch_size=width,
            rhs_compression=j["rhs"],
            factorization=method,
            dense_residual_storage="disk" if dense and j.get("disk") else "auto",
        )
    )
    record = dict(
        case=case,
        source=spec["source"],
        source_sha256=spec["source_sha256"],
        snapshot_sha256=digest,
        units=spec["units"],
        frequency_GHz=j["freq"],
        degree=j["degree"],
        angles=angles(j),
        settings=[v["properties"] for v in s["segments"]],
        dielectrics=s.get("dielectrics"),
        impedances=s.get("ibcs"),
    )
    return s, base, opts, record
