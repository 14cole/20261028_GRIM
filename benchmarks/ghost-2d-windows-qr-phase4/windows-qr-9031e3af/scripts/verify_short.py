"""Cross-check reduced sweeps against their own and original dense field peaks."""

import json
import sys
from collections import defaultdict
from functools import lru_cache

from tables import OUT, read_table
from verify import GATES, POLS, ROOT, close, read, unique


def field(t):
    return complex(float(t["real"]), float(t["imag"]))


@lru_cache(maxsize=12)
def reference(ref):
    records = defaultdict(dict)
    for r in read_table("dense/" + ref):
        records[r["pol"]][float(r["angle"])] = field(r)
    assert all(len(records[p]) == 361 for p in POLS)
    return records


@lru_cache(maxsize=4)
def full(ref):
    records = defaultdict(dict)
    for r in read_table("columns/" + ref):
        records[r["run"], r["pol"]][float(r["angle"])] = r
    return records


def verify_short(folder=OUT / "subsets", witness=OUT, exact=True):
    manifest = {j["label"]: j for path in (ROOT / "subsets").glob("*.json") for j in read(path)}
    original = unique("runs", "run", OUT)
    all_stats = unique("accuracy", "run pol", OUT)
    runs = unique("runs", "run", folder)
    results = unique("accuracy", "run pol", folder)
    factors = unique("factors", "run pol", folder)
    batches = unique("batches", "run index", folder)
    proposals = unique("proposals", "run index", folder)
    native = unique("native", "run index", folder)
    brief = unique("summary", "run", folder)
    if exact:
        assert set(runs) == {(r,) for r in manifest}
    links = defaultdict(set)
    fields = {}
    reduced = defaultdict(dict)
    for (name,), r in runs.items():
        j = manifest[name]
        assert r["profile"] == j["profile"] and r["variant"] == j["variant"]
        assert r["parent"] == j["parent"] and r["case"] == j["case"]
        parent = r["parent"] + "-lu"
        u = original[(parent,)]
        assert r["n"] == u["dofs"] and all(
            r[k] == u[k] for k in ("snapshot", "degree", "freq", "threads")
        )
        if r["profile"] == "lu":
            for v in read_table("dense/" + name, folder):
                key = name, v["pol"], float(v["angle"])
                assert key not in fields
                fields[key] = field(v)
            links[parent].add(name)
    for parent, lus in links.items():
        parent_field = reference(parent)
        for lu in sorted(lus):
            for c in read_table("columns/" + lu, folder):
                key = c["run"], c["pol"]
                angle = float(c["angle"])
                assert angle in parent_field[c["pol"]] and angle not in reduced[key]
                assert results[key]["lu"] == lu and results[key]["parent"] == parent
                reduced[key][angle] = c
            for name in manifest[lu]["sources"]:
                s = brief[name,]
                assert s["lu"] == lu
                for p in POLS:
                    est = results[name, p]
                    peak = max(map(abs, parent_field[p].values()))
                    close(peak, est["parent_peak"])
                    diff, actual, lu_change = [], [], []
                    for a, c in reduced[name, p].items():
                        value = field(c)
                        ref = fields[lu, p, a]
                        old = parent_field[p][a]
                        diff.append(abs(value - ref) / peak)
                        actual.append(abs(value - old) / peak)
                        lu_change.append(abs(ref - old) / peak)
                    close(max(diff), est["parent_scaled_peak"])
                    close(max(actual), est["vs_original"])
                    close(max(lu_change), est["dense_variation"])
                    assert len(diff) == int(s["angles"])
                    for data, name_of in ((diff, "parent_scaled_miss"), (actual, "original_miss")):
                        assert sum(z > GATES["field"] for z in data) == int(est[name_of])
                for k, m in (
                    ("p_miss", "physical_miss"),
                    ("e_miss", "equilibrated_miss"),
                    ("field_miss", "field_miss"),
                    ("field_miss_parent_peak", "parent_scaled_miss"),
                    ("field_miss_parent_LU", "original_miss"),
                ):
                    assert sum(int(results[name, p][m]) for p in POLS) == int(s[k])
    assert set(results) == set(reduced)
    print(f"Verified {len(results):,} short channel sweeps with both reference peaks.")
    short = 0
    seen = set()
    for w in read_table("witnesses", witness):
        p = w["pol"]
        parent = w["reference"]
        name, control = w["run"], w["control"]
        metric = w["metric"]
        limit = GATES[metric]
        assert (name, p, metric, control) not in seen
        seen.add((name, p, metric, control))
        stats = all_stats[name, p]
        assert stats["lu"] == parent
        inst = full(parent)[name, p]
        bad = {a for a, c in inst.items() if float(c[metric]) > limit}
        if control:
            initial = full(all_stats[control, p]["lu"])[control, p]
            bad = {a for a in bad if float(initial[a][metric]) <= limit}
        assert len(bad) == int(w["affected"]) and float(w["peak_angle"]) in bad
        assert max(float(inst[a][metric]) for a in bad) == float(w["peak"])
        for kind in ("shortest", "active"):
            r = w[kind]
            n = int(w[kind + "_count"])
            if r == name:
                assert n == 361
                continue
            v = results[r, p]
            assert (
                v["mesh"] == stats["mesh"]
                and v["parent"] == parent
                and v["variant"] == stats["variant"]
            )
            assert n == len(reduced[r, p]) and n < 361
            calls = int(factors[r, p].get("support_qr_attempts") or 0)
            assert int(w[kind + "_attempts"]) == calls and (calls > 0 or kind == "shortest")
            a = float(w[kind + "_peak_angle"])
            assert a in bad
            if kind == "active":
                cell = reduced[r, p][a]
                key = r, cell["batch"]
                b = batches[key]
                trial = proposals[key]
                verify = native[key]
                assert b["index"] == w["active_batch"] and b["pol"] == p
                assert cell["position"] == w["active_position"]
                assert b["count"] == w["active_width"] == trial["ncols"] == verify["count"]
                assert b["start"] == w["active_start"]
                assert int(b["accepted_batches"]) == 1 and int(b["fallback_batches"]) == 0
                assert int(b["native_checks"]) == 1 and not json.loads(verify["failures"])
                assert trial["rank"] == w["active_rank"] and int(trial["rank"]) > 0
                assert trial["rows"] == w["active_rows"] and 0 < int(trial["rows"]) < int(b["n"])
                local = int(cell["position"]) - int(b["start"])
                assert 0 <= local < int(b["count"])
                checks = json.loads(verify["checked"])
                assert len(checks) == int(b["count"])
                assert float(w["active_checked"]) == checks[local] <= GATES["physical"]

            def check(k, over):
                c = reduced[k, p][a]
                measured = float(c[metric])
                assert (measured > limit) == over
                if metric == "field":
                    val = abs(field(c) - fields[v["lu"], p, a]) / float(v["parent_peak"])
                    assert (val > limit) == over
                return measured

            assert check(r, True) == float(w[kind + "_measured"])
            if control:
                before = r[:-2] + "auto"
                assert results[before, p]["lu"] == v["lu"]
                check(before, False)
            short += int(kind == "shortest")
    for (name, p), v in all_stats.items():
        if v["variant"] in {"w-qr", "t-qr"}:
            for g in GATES:
                assert ((name, p, g, "") in seen) == bool(int(v[g + "_miss"]))
    print(f"Rechecked {len(seen)} failure groups. {short} have a shorter witness.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 1:
        raise SystemExit("Run without arguments and with assertions enabled.")
    verify_short()
