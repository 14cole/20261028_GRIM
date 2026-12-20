"""Reconcile original and current columns. No fit, polarization or batch substitution."""

import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import groupby
from operator import itemgetter


from config import RAW, PHASE4, POL, ROOT, read
from columns import audit, BAD_LIMITS
from records import complete
from tables import OUT, write, read_table
from design import group


def ranges(values):
    z = []
    for _, g in groupby(enumerate(sorted(set(values))), lambda x: x[1] - x[0]):
        seq = list(map(itemgetter(1), g))
        z.append(str(seq[0]) if len(seq) == 1 else f"{seq[0]}..{seq[-1]}")
    return " ".join(z)


def unpack(s):
    a = set()
    for part in s.split():
        fields = part.split("..")
        a.update(range(int(fields[0]), int(fields[-1]) + 1))
    return a


def mask(a, metric, scale=1.0):
    return {
        int(float(x["angle"]))
        for x in a
        if float(x[metric]) * scale > BAD_LIMITS[metric]
    }


@lru_cache(maxsize=3)
def previous(path):
    result = defaultdict(list)
    p = PHASE4 / "windows-qr-9031e3af" / path
    for row in read_table(p.name.removesuffix(".csv.gz"), p.parent):
        result[(row["run"], row["pol"])].append(row)
    return result


@lru_cache(maxsize=1)
def prior_active():
    folder = PHASE4 / "windows-qr-9031e3af" / "results" / "subsets"
    proposed = {(r["run"], r["index"]): r for r in read_table("proposals", folder)}
    selection = defaultdict(set)
    for b in read_table("batches", folder):
        q = proposed.get((b["run"], b["index"]))
        if (
            q
            and int(q["rank"] or 0) > 0
            and int(q["rows"]) < int(b["n"])
            and b["accepted_batches"] == "1"
            and b["native_checks"] == "1"
            and b["fallback_batches"] == "0"
        ):
            first = int(b["start"])
            selection[(b["run"], b["pol"])].update(
                range(first, first + int(b["count"]))
            )
    return selection


def previous_request(record):
    saved = group(int(record["id"][1:]))
    request = saved["requests"][record["request"]]
    grid = list(range(request["first_degree"], request["last_degree"] + 1))
    pol, met = record["pol"], record["metric"]
    ref = previous(request["column_records"])
    y = ref[(request["run"], pol)]
    assert [int(float(r["angle"])) for r in y] == grid
    then = mask(y, met)
    assert len(then) == record["reported"]
    target = unpack(saved["affected_angles_degrees"])
    assert len(target) == saved["affected_in_full_sweep"]
    ordkey = request.get("ordinary_control_for_regression")
    regress = record["classification"] == "new vs ordinary"
    original_delta = then - mask(ref[(ordkey, pol)], met) if regress else then
    if record["request"] == "full":
        assert target == original_delta
    else:
        if met == "field":
            p = (
                PHASE4
                / "windows-qr-9031e3af"
                / request["column_records"].replace("/columns/", "/dense/")
            )
            peaks = {
                float(x["peak"])
                for x in read_table(p.name.removesuffix(".csv.gz"), p.parent)
                if x["pol"] == pol
            }
            assert len(peaks) == 1
            sc = peaks.pop() / request["full_channel_dense_peak"]
            original_delta = original_delta & mask(y, met, sc)
            if regress:
                original_delta -= mask(ref[(ordkey, pol)], met, sc)
        if record["request"] == "active":
            positions = prior_active()[(request["run"], pol)]
            original_delta &= {grid[i] for i in positions}
        assert len(original_delta & target) == request["same_failing_angles"], record[
            "id"
        ]
    return saved, request, grid, pol, met, regress, then, target, original_delta


def phase4(record, data, stats, out):
    saved, request, grid, pol, met, regress, then, target, original_delta = (
        previous_request(record)
    )
    y = previous(request["column_records"])[(request["run"], pol)]
    row = dict(
        record,
        case=saved["case"],
        freq=saved["frequency_GHz"],
        threads=saved["threads"],
        degree=saved["degree"],
        unknowns=saved["unknowns"],
        width=request["configured_batch_width"],
        start=grid[0],
        count=len(grid),
        target=ranges(target),
        original_delta=ranges(original_delta),
    )
    tests = {}
    full_masks = {}
    active = {}
    arms = "BQR"
    for letter in arms:
        name = record["key"] + "-" + letter + record["fit"]
        s = stats[(name, pol)]
        now = data[(name, pol)]
        assert [r["angle"] for r in now] == grid
        assert s["mesh"] == record["prior_mesh"] and s["n"] == saved["unknowns"]
        assert s["mode"] == saved["fit"] and s["threads"] == saved["threads"]
        assert (
            s["backend"] == request["recorded_backend"] and s["width"] == row["width"]
        )
        assert (
            read(RAW / name / "input.json")["snapshot_sha256"]
            == saved["snapshot_sha256"]
        )
        worker = read(RAW / name / "worker.json")
        captured = [b for b in worker["batches"] if b["pol"] == pol]
        corrected = sum(
            v["count"]
            for v in worker["refinements"]
            if v["corrected"] and worker["batches"][v["index"]]["pol"] == pol
        )
        if letter == "Q":
            row["Q_hash_equal"] = worker["field_sha"] == record["prior_field"]
            row["Q_max_absolute_delta"] = max(
                abs(float(r[met]) - float(t[met])) for r, t in zip(now, y, strict=True)
            )
        q = mask(now, met)
        tests[letter] = q
        row[letter + "_miss"] = len(q)
        row[letter + "_peak"] = s[met]
        row[letter + "_at"] = s[met + "_angle"]
        row[letter + "_mask"] = ranges(q)
        row[letter + "_corrected"] = corrected
        row[letter + "_retry"] = sum(b["fallback_columns"] for b in captured)
        row[letter + "_attempts"] = sum(b["native_checks"] for b in captured)
        row[letter + "_passed"] = s["accepted"]
        active[letter] = set()
        for b in captured:
            if (
                b["accepted_batches"] == 1
                and not b["fallback_batches"]
                and any(
                    v["index"] == b["index"] and v["rank"] for v in worker["proposals"]
                )
                and any(
                    v["index"] == b["index"] and v["elided"] > 0 for v in worker["qr"]
                )
            ):
                active[letter].update(grid[b["start"] : b["start"] + b["count"]])
        row[letter + "_narrowed_angles"] = len(active[letter])
        fullpeak = request.get("full_channel_dense_peak", s["peak"])
        full_masks[letter] = mask(
            now, met, s["peak"] / fullpeak if met == "field" else 1.0
        )
        row[letter + "_scaled"] = len(full_masks[letter])
        row["request_peak"] = s["peak"]
        row["full_peak"] = fullpeak
    row["Q_mask_equal"] = tests["Q"] == then
    for left, right in (("B", "Q"), ("Q", "R"), ("B", "R")):
        for label, value in (
            ("new", tests[right] - tests[left]),
            ("fixed", tests[left] - tests[right]),
        ):
            row[right + "_vs_" + left + "_" + label] = len(value)
            row[right + "_vs_" + left + "_" + label + "_mask"] = ranges(value)
    for code, allm in (("", tests), ("_scaled", full_masks)):
        for arm in ("Q", "R"):
            delta = allm[arm] - allm["B"] if regress else allm[arm]
            row[arm + code + "_specific"] = len(delta & target)
            row[arm + code + "_specific_mask"] = ranges(delta & target)
            row[arm + code + "_still_missed"] = len(allm[arm] & target)
    for arm in ("Q", "R"):
        selected = tests[arm] & full_masks[arm] & target
        if regress:
            selected -= tests["B"] | full_masks["B"]
        if record["request"] == "active":
            selected &= active[arm]
        row[arm + "_reproduced"] = len(selected)
        row[arm + "_reproduced_mask"] = ranges(selected)
    row["historical_reproduced"] = len(original_delta & target)
    out.append(row)


def transitions(data, stats, out):
    for (label, pol), a in sorted(data.items()):
        j = stats[(label, pol)]
        if j["arm"] != "R" or j["rhs"] != "auto":
            continue
        prefix = label.rsplit("-", 1)[0]
        fit = j["mode"][0]
        for arm in ("B", "Q", "RD"):
            control = prefix + "-" + arm[0] + fit + arm[1:]
            if (control, pol) not in data:
                continue
            y = data[(control, pol)]
            assert len(a) == len(y)
            m = stats[(control, pol)]
            assert j["mesh"] == m["mesh"] and j["n"] == m["n"]
            row = dict(
                control=control,
                candidate=label,
                pol=pol,
                case=j["case"],
                key=j["key"],
                mode=j["mode"],
                degree=j["degree"],
                threads=j["threads"],
                freq=j["freq"],
                backend=j["backend"],
                diagnostic=j["diagnostic"],
                columns=len(a),
            )
            inc = set()
            base = set()
            for met in BAD_LIMITS:
                old, now = mask(y, met), mask(a, met)
                inc.update(now)
                base.update(old)
                for k, r in [
                    ("old", old),
                    ("new", now),
                    ("added", now - old),
                    ("resolved", old - now),
                ]:
                    row[met + "_" + k] = len(r)
                    row[met + "_" + k + "_mask"] = ranges(r)
                row[met + "_change"] = j[met] - m[met]
            row.update(
                any_old=len(base),
                any_new=len(inc),
                introduced=len(inc - base),
                resolved=len(base - inc),
            )
            c = read(RAW / control / "done.json")
            r = read(RAW / label / "done.json")
            row.update(
                same_solution=c["solution"] == r["solution"],
                same_field=c["field"] == r["field"],
            )
            row["field_delta"] = (
                max(
                    abs(complex(u["real"], u["imag"]) - complex(v["real"], v["imag"]))
                    for u, v in zip(a, y, strict=True)
                )
                / j["peak"]
            )
            out.append(row)


def combined(summary):
    by = defaultdict(list)
    for r in summary:
        by[r["run"]].append(r)
    for run, items in by.items():
        assert tuple(r["pol"] for r in items) == POL
        one, two = items
        record = {
            k: one[k]
            for k in (
                "run",
                "lu",
                "key",
                "case",
                "freq",
                "degree",
                "n",
                "mode",
                "rhs",
                "arm",
                "width",
                "threads",
                "first",
                "last",
                "backend",
                "diagnostic",
                "gate",
                "dense_gate",
            )
        }
        record.update(
            columns=sum(r["columns"] for r in items),
            accepted=all(r["accepted"] for r in items),
        )
        for m in (*BAD_LIMITS, "any", "retained_e", "operator_e"):
            record[m + "_miss"] = sum(r[m + "_miss"] for r in items)
        for m in (
            *BAD_LIMITS,
            "retained_p",
            "retained_e",
            "operator_p",
            "operator_e",
            "relative_L2",
        ):
            record[m] = max(r[m] for r in items)
        record["numerical_miss"] = sum(r["backward_miss"] for r in items)
        yield record


def collect(subset, dest):
    mapping = defaultdict(list)
    for record in read(ROOT / "requests.json"):
        mapping[record["key"]].append(record)
    output = defaultdict(list)
    for phase, j in complete():
        if j["profile"] != "lu" or subset and j["key"] not in subset:
            continue
        ref = j["label"]
        summary, batches, rows, dense = audit(ref)
        records = defaultdict(list)
        stats = {}
        for r in rows:
            records[r["run"], r["pol"]].append(r)
        for r in summary:
            stats[r["run"], r["pol"]] = r
            a = records[r["run"], r["pol"]]
            r["backward_miss"] = len(mask(a, "physical") | mask(a, "equilibrated"))
            for met in BAD_LIMITS:
                r[met + "_mask"] = ranges(mask(a, met))
        for v in mapping[j["key"]]:
            phase4(v, records, stats, output["failure_groups"])
        transitions(records, stats, output["transitions"])
        for k, seq in [
            ("accuracy", summary),
            ("sections", batches),
            ("combined", combined(summary)),
        ]:
            output[k].extend(seq)
        write("columns/" + ref, rows, dest, zipped=True)
        write("dense/" + ref, dense, dest, zipped=True)
        print(phase, ref, len(rows), len(dense), flush=True)
    for k, seq in output.items():
        write(k, seq, dest)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="+")
    options = parser.parse_args()
    info = collect(options.only, RAW / "partial" if options.only else OUT)
    print({k: len(v) for k, v in info.items()})
