"""Link extra captures to an independently solved LU only after exact matches.

Only the reference used to audit a result is shared. No solution enters a new
solve. The application and the data from the original workers are untouched.
"""

from functools import lru_cache

from verify import ROOT, read

SPEC = ROOT / "plans" / "reference" / "linked.json"


@lru_cache
def declaration():
    return read(SPEC) if SPEC.is_file() else {}


def reference_for(key):
    return declaration().get(key, {}).get("reference", key + "-lu")


def by_reference(reference):
    out = {}
    for entry in declaration().values():
        if entry["reference"] == reference:
            assert not set(out).intersection(entry["sources"])
            out.update(entry["sources"])
    return out


def checked_source(raw, reference, name):
    parent = by_reference(reference).get(name)
    if parent is None:
        return name
    # No relabeling based on a close residual, a selected subset or a norm.
    for k in (name, parent, reference):
        assert read(raw / k / "done.json")["exit"] == 0
        assert read(raw / k / "input.json") == read(raw / name / "input.json")
    first, second = (read(raw / k / "worker.json") for k in (name, parent))
    keys = "variant case freq degree width order path mode rhs".split()
    assert all(first["job"][k] == second["job"][k] for k in keys)
    assert first["field_sha"] == second["field_sha"]
    for a, b in zip(first["batches"], second["batches"], strict=True):
        assert all(a[x] == b[x] for x in "index pol start n count mesh rhs solution retained_r".split())
    return parent


def verify_links():
    if not declaration():
        return
    from tables import OUT
    from verify import unique

    statistics = unique("accuracy", "run pol", OUT)
    batches = unique("batches", "run index", OUT)
    runs = unique("runs", "run", OUT)
    for key, entry in declaration().items():
        assert (key + "-lu",) not in runs
        lu = entry["reference"]
        assert runs[lu,]["profile"] == "lu"
        source = read(ROOT / "plans" / entry["manifest"])
        available = next(r for r in source if r["label"] == lu)["sources"]
        columns = unique("columns/" + lu, "run pol position", OUT)
        for target, original in entry["sources"].items():
            assert target.startswith(key + "-") and original in available
            a, b = runs[target,], runs[original,]
            assert all(
                a[x] == b[x]
                for x in "profile snapshot variant width order dofs hash_b hash_x field".split()
            )
            assert a["profile"] == "capture" and a["threads"] != b["threads"]
            for i in map(str, range(4)):
                assert all(
                    batches[target, i][x] == batches[original, i][x]
                    for x in "rhs solution retained_r mesh n start count".split()
                )
            for p in ("VV", "HH"):
                assert statistics[target, p]["lu"] == statistics[original, p]["lu"] == lu
                for i in map(str, range(361)):
                    x = columns[target, p, i]
                    assert columns[original, p, i] == dict(x, run=original)
            print(target, "matched", original, "for all 722 linked comparisons to", lu)
