"""Cross-check injected replay, exact row probes and independent field attribution."""

from collections import defaultdict
import math
from tables import OUT, write, read_table
from config import read, sha, ROOT, RAW, LIMIT, FIELD


def replay(tag, item, arg):
    events = item["history"]
    attempts = [evt for evt in events if evt["event"] == "before"]
    completed = [evt for evt in events if evt["event"] == "accepted"]
    late = [evt for evt in events if evt["event"] == "inject"]
    assert len(late) == 1
    selection = item.get("selection", {})
    rejected = item.get("error") or {}
    rows = item.get("field_rows", [])
    backward = item.get("solution_checks", [])
    bmiss = 0
    fmiss = 0
    for r in backward:
        assert (
            max(r["dense_physical"]) <= LIMIT and max(r["dense_equilibrated"]) <= LIMIT
        )
        bmiss += sum(
            max(p, e) > LIMIT
            for p, e in zip(r["physical"], r["equilibrated"], strict=True)
        )
    for r in rows:
        field = complex(r["real"], r["imag"])
        ref = complex(r["dense_real"], r["dense_imag"])
        group = [x for x in rows if (x["f"], x["pol"]) == (r["f"], r["pol"])]
        assert r["dense_peak"] == max(
            abs(complex(x["dense_real"], x["dense_imag"])) for x in group
        )
        err = abs(field - ref) / r["dense_peak"]
        assert math.isclose(err, r["difference"], rel_tol=2e-15)
        fmiss += err > FIELD
    if not rejected:
        assert bmiss == item["backward_miss"] and fmiss == item["field_miss"]
        assert len(rows) == len(item["angles"]) * 2 * len(item["frequencies"])
    else:
        assert not rows and not backward
    assert item["scope_cleared"]
    retry = [r for r in attempts if r["at"] > late[0]["at"]]
    price = item["actual_price"]
    injected = late[0]["at"]
    return dict(
        tag=tag,
        variant=item["variant"],
        case=item["case"],
        threads=arg["threads"],
        degree=item["degree"],
        freq=item["frequencies"],
        budget_GiB=price["budget"],
        initial=price["selected"],
        admitted=price["retry"],
        backend=item.get("backend"),
        selection=selection.get("selected"),
        error=rejected.get("kind"),
        cause=rejected.get("cause"),
        scope_cleared=item["scope_cleared"],
        factor_gone=item["discarded_factor_released"],
        released_on_retry=retry[0]["previous_released"] if retry else None,
        accepted_before=late[0]["after"],
        accepted_total=len(completed),
        restart_batches=len(retry),
        factors=[r["factor"] for r in attempts],
        returned=len(rows),
        physical=max((max(r["physical"]) for r in backward), default=None),
        equilibrated=max((max(r["equilibrated"]) for r in backward), default=None),
        field=item.get("field_max"),
        backward_misses=item.get("backward_miss"),
        field_misses=item.get("field_miss"),
        live_checks=item.get("budget_checks"),
        inject_s=injected,
        elapsed_s=item["elapsed_s"],
        after_inject_s=item["elapsed_s"] - injected,
        time_to_next_batch_s=(retry[0]["at"] - injected if retry else None),
        failed_attempts=selection.get("failed_attempts"),
    )


def transfer(source, directory, data):
    path = directory / source["file"]
    assert sha(path) == source["digest"]
    raw = list(read_table("field_split", directory))
    assert len(raw) == source["columns"]
    for r in raw:

        def z(k):
            v = complex(float(r[k + "_re"]), float(r[k + "_im"]))
            assert math.isclose(abs(v), float(r[k]), rel_tol=1e-14)
            return v

        observed = z("measured")
        parts = z("retained") + z("operator") + z("dense")
        closure = abs(observed - parts)
        assert math.isclose(closure, float(r["closure"]), abs_tol=1e-24, rel_tol=1e-12)
        # Numerical diagnostics, never a replacement acceptance check.
        r["measured_miss"] = abs(observed) > FIELD
        r["operator_miss"] = abs(z("operator")) > FIELD
        r["retained_miss"] = abs(z("retained")) > FIELD
        r["op_exceeds_despite_remainder"] = (
            abs(z("operator")) > FIELD + abs(z("retained")) + abs(z("dense")) + closure
        )
        r["retained_exceeds_despite_remainder"] = (
            abs(z("retained")) > FIELD + abs(z("operator")) + abs(z("dense")) + closure
        )
        assert r["measured_miss"] or not (
            r["op_exceeds_despite_remainder"] or r["retained_exceeds_despite_remainder"]
        )
        data.append(r)


def solve():
    replays, tiles, rowhits, fields, probes = [], [], [], [], []
    denser, precision, compensated = [], [], []
    for path in sorted((OUT / "diagnostics").glob("*.json")):
        tag = path.stem
        directory = RAW / "diagnostics" / tag
        x = read(path)
        item = x["results"]
        sig = x["signature"]
        name = sig["name"]
        assert sha(ROOT / "scripts" / (name + ".py")) == sig["script"], tag
        assert (
            sha(directory / "result.json") == x["result_sha256"]
            and read(directory / "result.json") == item
        )
        probes.append(
            dict(
                tag=tag,
                test=name,
                arm=sig["arm"],
                budget=sig["threads"],
                arguments=sig["args"],
                started=x["start"],
                wall_s=x["wall_s"],
                records=len(item) if isinstance(item, list) else 1,
                leftovers=x["leftovers"],
            )
        )
        if name == "stress_recovery":
            replays.append(replay(tag, item, sig))
        elif name == "field_split":
            transfer(item, directory, fields)
        elif name in ("reference_probe", "reference_edges"):
            if name == "reference_edges":
                compensated.extend(item["equations"])
            selected = item if name == "reference_probe" else item["extra"]
            for case in selected:
                denser.extend(case["checks"])
                precision.extend(case["comparisons"])
        elif name == "row_diagnostics":
            for rec in item:
                for source in ["dense", "operator", "retained"]:
                    rowhits.append(
                        dict(
                            **{
                                k: v
                                for k, v in rec.items()
                                if k not in ("dense", "operator", "retained")
                            },
                            component=source,
                            **{"component_" + k: v for k, v in rec[source].items()},
                        )
                    )
        elif name == "tile_equations":
            for rec in item:
                for batch in rec["batches"]:
                    v = {k: u for k, u in rec.items() if k != "batches"}
                    v.update({k: u for k, u in batch.items() if k != "ids"})
                    tiles.append(v)
        else:
            assert name in ("stress_tile", "stress_qr")
    write("diagnostics/index", probes)
    write("replay", replays)
    write("tile_equations", tiles)
    write("row_attribution", rowhits)
    write("reference_checks", denser)
    if precision:
        by_lu = {}
        for r in precision:
            if r["lu"] not in by_lu:
                by_lu[r["lu"]] = {
                    (x["run"], x["pol"], x["angle"]): x
                    for x in read_table("columns/" + r["lu"])
                }
            archived = by_lu[r["lu"]][r["run"], r["pol"], str(r["angle"])]
            assert math.isclose(r["raw"], float(archived["field"]), rel_tol=2e-14)
            assert r["raw_fail"] == (float(archived["field"]) > FIELD)
        write("reference_sensitivity", precision)
    if compensated:
        for lu in sorted({r["lu"] for r in compensated}):
            original = {
                (x["run"], x["pol"], int(x["angle"])): x
                for x in read_table("columns/" + lu)
            }
            for r in compensated:
                if r["lu"] != lu:
                    continue
                x = original[r["run"], r["pol"], r["angle"]]
                assert r["decimal_difference"] <= 2e-15 * r["peak_residual"]
                for m in ("physical", "equilibrated"):
                    r["raw_" + m] = float(x[m])
                    r["delta_" + m] = r["compensated_" + m] - float(x[m])
                r["raw_fail"] = (
                    max(float(x[m]) for m in ("physical", "equilibrated")) > LIMIT
                )
        write("equation_sensitivity", compensated)
    if fields:
        write("field_terms", fields, zipped=True)
        grouped = defaultdict(list)
        source = {(r["run"], r["pol"]): r for r in read_table("accuracy")}
        for r in fields:
            grouped[(r["run"], r["pol"])].append(r)
        compact = []
        for key, arr in sorted(grouped.items()):
            a = source[key]
            rec = dict(run=key[0], pol=key[1], n=a["n"], columns=len(arr))
            assert len(arr) == len({r["angle"] for r in arr}) == int(a["columns"])
            for k in "measured_miss operator_miss retained_miss op_exceeds_despite_remainder retained_exceeds_despite_remainder".split():
                rec[k] = sum(r[k] for r in arr)
            for k in "measured retained operator dense closure projection_roundoff reproject_x reproject_y".split():
                rec[k] = max(float(r[k]) for r in arr)
            assert rec["measured_miss"] == int(a["field_miss"]) and math.isclose(
                rec["measured"], float(a["field"]), rel_tol=2e-14
            )
            v = max(arr, key=lambda v: float(v["measured"]))
            rec["angle"] = v["angle"]
            for k in "operator retained dense closure".split():
                rec[k + "_at_peak"] = v[k]
            compact.append(rec)
        write("field_attribution", compact)
    print(
        "verified",
        len(probes),
        "probes,",
        len(replays),
        "replays,",
        len(rowhits),
        "row terms,",
        len(tiles),
        "tile batches,",
        len(fields),
        "complex field splits",
    )


if __name__ == "__main__":
    solve()
