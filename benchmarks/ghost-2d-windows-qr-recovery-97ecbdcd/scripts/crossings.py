"""Trace all pass-to-fail and fail-to-pass changes in the selected archive.

This reducer uses portable evidence only. Diagnostic field improvements never
replace the baseline reference used to score the tests.
"""

from collections import Counter, defaultdict
from math import isclose

from tables import read_table, write

ERROR = dict(physical=1e-12, equilibrated=1e-12, field=1e-10)
ARMS = "BQR"


def index(name):
    answer = {}
    for v in read_table(name):
        k = (v["run"], v["pol"], int(v["angle"]))
        assert k not in answer, k
        answer[k] = v
    return answer


def metrics(r):
    return "".join(k[0] for k, limit in ERROR.items() if float(r[k]) > limit)


def compare(r, pol, angle, columns, terms, sensitive, compensated):
    head, tail = r["run"].split("-R")
    source = {arm: (head + "-" + arm + tail, pol, angle) for arm in ARMS}
    records = {arm: columns[k] for arm, k in source.items()}
    masks = {arm: metrics(v) for arm, v in records.items()}
    if len(set(masks.values())) == 1:
        return
    result = dict(
        run=r["run"],
        case=r["case"],
        threads=r["threads"],
        degree=r["degree"],
        fit=r["fit"],
        pol=pol,
        angle=angle,
        introduced=not masks["B"] and bool(masks["R"]),
        resolved=bool(masks["B"]) and not masks["R"],
        changed_from_Q=masks["Q"] != masks["R"],
    )
    for arm, v in records.items():
        tag = arm + "_"
        result[tag + "mask"] = masks[arm]
        for k in (*ERROR, "retained_e", "operator_e", "retained_p", "operator_p"):
            result[tag + k] = float(v[k])
        for metric, code in (("equilibrated", "e"), ("physical", "p")):
            if code not in masks[arm]:
                continue
            retained = float(v["retained_" + code])
            operator = float(v["operator_" + code])
            limit = ERROR[metric]
            result[tag + code + "_op_sufficient"] = operator > limit + retained
            result[tag + code + "_solve_sufficient"] = retained > limit + operator
        precise = compensated.get(source[arm])
        if precise:
            for k in (
                "compensated_physical",
                "compensated_equilibrated",
                "compensated_fail",
            ):
                result[tag + k] = precise[k]
        if "f" not in "".join(masks.values()):
            continue
        diag = sensitive.get(source[arm])
        split = terms.get(source[arm])
        if diag:
            assert isclose(
                float(diag["raw"]), float(v["field"]), rel_tol=1e-12, abs_tol=1e-28
            )
            assert (diag["raw_fail"] == "True") == ("f" in masks[arm])
            result[tag + "refined_field"] = float(diag["refined"])
            result[tag + "refined_fail"] = diag["refined_fail"] == "True"
        if split:
            assert isclose(
                float(split["measured"]),
                float(v["field"]),
                rel_tol=1e-12,
                abs_tol=1e-28,
            )
            for k in (
                "retained",
                "operator",
                "dense",
                "closure",
                "op_exceeds_despite_remainder",
                "retained_exceeds_despite_remainder",
            ):
                result[tag + "field_" + k] = split[k]
    if "f" in masks["R"] and "f" not in masks["B"]:
        if all(arm + "_refined_fail" in result for arm in "BR"):
            result["refined_field_addition"] = (
                result["R_refined_fail"] and not result["B_refined_fail"]
            )
        if all(source[arm] in terms for arm in "BR"):

            def value(arm, k):
                x = terms[source[arm]]
                return complex(float(x[k + "_re"]), float(x[k + "_im"]))

            for k in ("measured", "operator", "retained", "dense"):
                result["change_" + k] = abs(value("R", k) - value("B", k))
    return result


def main():
    scopes = defaultdict(list)
    acc = {(x["run"], x["pol"]): x for x in read_table("accuracy")}
    for r in read_table("scope_members"):
        if r["scope"] == "archive":
            x = acc[r["run"], "VV"]
            scopes[x["lu"]].append(dict(**r, degree=x["degree"], case=x["case"]))
    terms = index("field_terms")
    sensitive = index("reference_sensitivity")
    compensated = index("equation_sensitivity")
    changes = []
    for key, group in sorted(scopes.items()):
        data = index("columns/" + key)
        for t in group:
            for p in ("VV", "HH"):
                assert acc[t["run"], p]["lu"] == key
                for angle in range(361):
                    row = compare(t, p, angle, data, terms, sensitive, compensated)
                    if row:
                        changes.append(row)
    extra = [x for x in changes if x["introduced"]]
    fixed = [x for x in changes if x["resolved"]]
    (summary,) = [
        r
        for r in read_table("scope_comparisons")
        if (r["scope"], r["threads"], r["fit"]) == ("archive", "both", "all")
    ]
    assert int(summary["R_vs_B_introduced"]) == len(extra)
    assert int(summary["R_vs_B_resolved"]) == len(fixed)
    write("archive_transitions", changes, zipped=True)
    write("archive_additions", extra)
    print(
        "archive",
        len(extra),
        "introduced",
        len(fixed),
        "resolved",
        len(changes),
        "column mask changes including overlap",
    )
    print(
        "added errors",
        Counter(x["R_mask"] for x in extra),
        "field additions after reference probe",
        Counter(r.get("refined_field_addition") for r in extra if "f" in r["R_mask"]),
    )


if __name__ == "__main__":
    main()
