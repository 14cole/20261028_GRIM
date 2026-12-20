"""Freeze public inputs. The baseline, older QR and recovery arms consume the same snapshots."""

import hashlib
import json
from config import ROOT, PRIOR, PHASE4, CONTROL, RAW, read, setup, dump, sha


def signature(s):
    return hashlib.sha256(
        json.dumps(
            {k: v for k, v in s.items() if k != "source_path"}, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def build():

    g = setup(CONTROL)
    import geometry
    import scripts.benchmark_twod_asymmetric as bench
    from ghost_backend.runs.inputs import load_geometry_snapshot

    kit = RAW / "kit" / "linux"
    last = PHASE4 / "windows-qr-9031e3af"
    saved = read(last / "snapshots.json")
    cases = {}

    def add(name, s, expected=None, units="meters", source=None):
        s = {k: v for k, v in s.items() if k != "source_path"}
        sig = signature(s)
        if expected is not None:
            assert sig == expected, (name, sig, expected)
        if name in saved:
            assert sig == saved[name]["snapshot_sha256"]
        cases[name] = {"snapshot": s, "sha256": sig, "units": units, "source": source}

    for p in sorted((PHASE4 / "failures" / "geometries").glob("*.json")):
        add(p.stem, read(p))
    for path in sorted((PHASE4 / "failures" / "groups").glob("F*.json")):
        r = read(path)
        assert cases[r["case"]]["sha256"] == r["snapshot_sha256"]
    for k in (100, 200, 400):
        x = (ROOT / "n5.geo").read_text(encoding="utf8")
        assert x.count("2 100 0 1 0") == 1
        s = bench.build_geometry_snapshot(
            *bench.parse_geometry(x.replace("2 100 0 1 0", f"2 {k} 0 1 0"))
        )
        add("n5_" + str(k), s, read(kit / "raw" / f"full{k}-original.json")["snapshot"])
    for k in ("half-base", "tiled-orig"):
        assert cases["coatLarge"]["sha256"] == read(kit / "raw" / (k + ".json"))["snapshot"]
    for k in ("coat", "tilted60", "bodies600", "bodies100mm"):
        s, b, opts, spec = geometry.definition(k, "compressed")
        add(k, s, source=spec["source"])
    import copy

    for n in (36, 64, 96):
        s = copy.deepcopy(cases["coat"]["snapshot"])
        for seg in s["segments"]:
            seg["properties"][1] = str(n)
        add(f"small{n}", s)
    s = copy.deepcopy(cases["coat"]["snapshot"])
    s["dielectrics"][0][3:5] = ["1.3", "-0.02"]
    add("coatMag", s)
    item = saved["coatIBC"]
    s, b = load_geometry_snapshot(str(g / item["source"]), {})
    for seg in s["segments"]:
        seg["properties"][1] = "120"
    add("coatIBC", s, source=item["source"])
    for n in range(1, 11):
        k = f"air{n}"
        s, b, opts, spec = geometry.definition(k, "compressed")
        assert spec == read(PRIOR / "results" / "geometry.json")[k]
        add(k, s, spec["snapshot_sha256"], spec["units"], spec["source"])
    data = {
        "cases": cases,
        "prior": {
            k: sha(kit / k)
            for k in ("n5.geo", "source-manifest.json", "01-qr-correction-recovery.patch")
        },
    }
    assert all(sha(ROOT / k) == v for k, v in data["prior"].items())
    dest = ROOT / "inputs.json"
    if dest.exists():
        assert read(dest) == data
    else:
        dump(dest, data)
    print(len(cases), "snapshots including all 136 archived group identities and five Linux anchors")


def definition(j):
    import scripts.benchmark_twod_asymmetric as bench
    from ghost_backend.execution.options import validate_options

    spec = read(ROOT / "inputs.json")["cases"][j["case"]]
    s = spec["snapshot"]
    sig = signature(s)
    assert sig == spec["sha256"]
    base = bench.ROOT
    if spec["source"]:
        base = (base / spec["source"]).parent
    air = j["case"].startswith("air")
    dense = j["profile"] == "lu"
    if air:
        import geometry

        other, base, opts, desc = geometry.definition(j["case"], "dense" if dense else "compressed")
        assert signature(other) == sig and j["freq"] == desc["frequency"]
        s = other
    else:
        opts = {"mesh_strategy": "global"}
    settings = validate_options(
        dict(
            opts,
            assembly_threads=j["threads"],
            blas_threads=j["threads"],
            basis_order=j["degree"],
            angle_batch_size=j["width"],
            rhs_compression=j["rhs"],
            factorization="dense" if dense else j.get("factorization", "compressed"),
            dense_residual_storage="disk" if dense and j.get("disk") else "auto",
        )
    )
    grid = list(range(j["start"], j["start"] + j["count"]))
    assert len(grid) == j["count"] and min(grid) >= 0 and max(grid) <= 360
    return (
        s,
        str(base),
        settings,
        dict(
            case=j["case"],
            units=spec["units"],
            frequency_GHz=j["freq"],
            degree=j["degree"],
            angles=grid,
            snapshot_sha256=sig,
        ),
    )


if __name__ == "__main__":
    build()
