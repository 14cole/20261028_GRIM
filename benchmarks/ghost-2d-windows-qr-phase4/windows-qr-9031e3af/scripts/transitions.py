"""Count exact same-column transitions. Works on the portable CSV set."""

from collections import defaultdict

from tables import read_table, write
from verify import GATES, POLS

COMPARISONS = {
    "default": ("s-auto", "w-qr"),
    "cost": ("t-qr", "w-qr"),
    "costOff": ("t-off", "w-off"),
    "costAuto": ("t-auto", "w-auto"),
    "fitQR": ("s-qr", "w-qr"),
    "fitAuto": ("s-auto", "w-auto"),
    "fitOff": ("s-off", "w-off"),
    "tightQR": ("s-qr", "t-qr"),
    "tightAuto": ("s-auto", "t-auto"),
    "tightOff": ("s-off", "t-off"),
}
for fit in ("s", "t", "w"):
    for tag, a, b in (
        ("QR", "auto", "qr"),
        ("Rhs", "off", "qr"),
        ("Auto", "off", "auto"),
        ("Disable", "auto", "idle"),
        ("DisableOff", "off", "idleoff"),
        ("NoRHS", "off", "qroff"),
    ):
        COMPARISONS[fit + tag] = (fit + "-" + a, fit + "-" + b)


def display(angles):
    """Compress only consecutive increasing 1° spans. Preserve input order."""
    series = []
    for v in map(float, angles):
        if series and v == series[-1][1] + 1:
            series[-1][1] = v
        else:
            series.append([v, v])
    return " ".join(f"{a:g}" if a == b else f"{a:g}..{b:g}" for a, b in series)


def transitions():
    records = []
    witnesses = []
    runs = {r["run"]: r for r in read_table("runs")}
    families = defaultdict(dict)
    refs = {}
    for s in read_table("accuracy"):
        name = s["run"]
        r = runs[name]
        key = r["key"].replace("switch", "main")
        assert families[key].setdefault(s["variant"], name) == name
        refs[name] = s["lu"]
    for key, variants in families.items():
        data = defaultdict(list)
        lu_names = {refs[k] for k in variants.values()}
        assert len({runs[k]["field"] for k in lu_names}) == 1
        for lu in sorted(lu_names):
            for c in read_table("columns/" + lu):
                if c["run"] not in variants.values():
                    continue
                values = {k: float(c[k]) for k in (*GATES, "retained_e", "operator_e", "relative_L2")}
                bad = {k: v > GATES[k] for k, v in values.items() if k in GATES}
                bad["any"] = any(bad.values())
                curve = data[c["run"], c["pol"]]
                assert int(c["position"]) == len(curve)
                curve.append((float(c["angle"]), values, bad))
        for label, (a, b) in COMPARISONS.items():
            if a not in variants or b not in variants:
                continue
            k, candidate_name = variants[a], variants[b]
            x, y = runs[k], runs[candidate_name]
            for f in (
                "snapshot",
                "input",
                "dofs",
                "width",
                "threads",
                "degree",
                "freq",
                "order",
                "case",
            ):
                assert x[f] == y[f]
            for p in POLS:
                left, right = data[k, p], data[candidate_name, p]
                assert [r[0] for r in left] == [r[0] for r in right] and len(left) == 361
                r = dict(
                    key=key,
                    contrast=label,
                    control=k,
                    candidate=candidate_name,
                    pol=p,
                    columns=len(left),
                    control_backend=x["backend"],
                    candidate_backend=y["backend"],
                    support_qr_attempts=y["support_qr_attempts"],
                    **{f: y[f] for f in "block case degree freq threads width order dofs".split()},
                )
                for measure in ("relative_L2", "retained_e", "operator_e"):
                    for suffix, curve in [("A", left), ("B", right)]:
                        position = max(curve, key=lambda point: point[1][measure])
                        r[measure + "_peak_" + suffix] = position[1][measure]
                        r[measure + "_angle_" + suffix] = position[0]
                for metric in (*GATES, "any"):
                    i0 = {i for i, z in enumerate(left) if z[2][metric]}
                    i1 = {i for i, z in enumerate(right) if z[2][metric]}
                    lost = i1 - i0
                    if metric != "any":
                        r[metric + "_peak_A"] = max(t[1][metric] for t in left)
                        r[metric + "_peak_B"] = max(t[1][metric] for t in right)
                    for suffix, indices in (
                        ("A", i0),
                        ("B", i1),
                        ("new", lost),
                        ("cleared", i0 - i1),
                        ("repeat", i0 & i1),
                    ):
                        r[metric + "_" + suffix] = len(indices)
                    assert len(i0) + len(lost) - len(i0 - i1) == len(i1)
                    r[metric + "_new_angles"] = display(right[i][0] for i in sorted(lost))
                    if lost and metric != "any":
                        worst = max(sorted(lost), key=lambda i: right[i][1][metric])
                        first = min(lost)
                        witnesses.append(
                            dict(
                                contrast=label,
                                control=k,
                                candidate=candidate_name,
                                pol=p,
                                metric=metric,
                                count=len(lost),
                                first_index=first,
                                first_angle=right[first][0],
                                worst_index=worst,
                                worst_angle=right[worst][0],
                                previous=left[worst][1][metric],
                                current=right[worst][1][metric],
                                previous_other_limit=left[worst][2]["any"],
                                retained_E=right[worst][1]["retained_e"],
                                operator_E=right[worst][1]["operator_e"],
                                support_qr_attempts=y["support_qr_attempts"],
                            )
                        )
                records.append(r)
    write("transitions", records, zipped=True)
    write("new_misses", witnesses)
    print(len(records), "channel contrasts", len(witnesses), "metric-specific regressions")
    for z in ("default", "cost", "fitQR", "sQR", "wQR", "tQR", "wRhs", "tRhs"):
        g = [v for v in records if v["contrast"] == z]
        print(
            z,
            len(g),
            "channels, any A B new cleared",
            *[sum(v["any_" + k] for v in g) for k in ("A", "B", "new", "cleared")],
        )


if __name__ == "__main__":
    transitions()
