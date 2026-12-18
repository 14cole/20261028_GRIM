"""Minimized witnesses and all short trials. Counts use original limits without slack."""

import json
from collections import defaultdict

from rollup import fmt, save
from tables import OUT, read_table, write
from transitions import display
from verify import GATES


def lookup(folder):
    a = {r["run"]: r for r in read_table("runs", folder)}
    s = {(r["run"], r["pol"]): r for r in read_table("accuracy", folder)}
    return a, s


def data(folder, lu):
    result = defaultdict(dict)
    for r in read_table("columns/" + lu, folder):
        result[r["run"], r["pol"]][float(r["angle"])] = r
    return result


def short_table(sub, runs, results, groups):
    factors = {(a["run"], a["pol"]): a for a in read_table("factors", sub)}
    doc = [
        "# Reduced angular trials",
        "",
        "[Report](../README.md) · [Reproduction](../REPRODUCE.md) · [Cases](../results/subsets/accuracy.csv) · [Selected witnesses](witnesses.md)",
        "",
        "Every run has a fresh identical-mesh LU comparison. P and E use all system rows. F short uses the maximum dense field within the short sweep. F parent uses the original 361-direction reference peak as denominator and the short LU at that angle. Both channels are included. The reduction does not change limits. An isolated angle uses a direct solve even if the setting selects angular compression.",
        "",
    ]
    last = None
    for u in read_table("summary", sub):
        name = u["run"]
        r = runs[name]
        if last != r["plan"]:
            last = r["plan"]
            doc.extend(
                [
                    "",
                    "## " + last,
                    "",
                    "| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
        red = sum(int(factors[name, p].get("support_qr_attempts") or 0) for p in ("VV", "HH"))
        assert results[name, "VV"]["lu"] == u["lu"]
        assert int(u["angles"]) == int(r["angles"])
        span = groups[name, "VV"]
        doc.append(
            f"| [{name}](../results/subsets/columns/{u['lu']}.csv.gz) | {display(span)} | {len(span)} | {r['width']} | {r['calls']} | {red} | {u['p_miss']} / {u['e_miss']} / {u['field_miss']} | {u['field_miss_parent_peak']} | {fmt(u['max_equilibrated'])} |"
        )
    save("reduced", doc)
    return factors


def collect():
    runs, report = lookup(OUT)
    sub = OUT / "subsets"
    small, short = lookup(sub)
    groups = {}
    related = defaultdict(list)
    for name, r in small.items():
        if r["profile"] == "lu":
            groups.update(data(sub, name))
            continue
        for p in ("VV", "HH"):
            item = short[name, p]
            parent = item["parent"]
            assert runs[parent]["snapshot"] == r["snapshot"]
            related[parent, p, r["variant"]].append(name)
    factors = short_table(sub, small, short, groups)

    def index(name):
        return {(v["run"], v["index"]): v for v in read_table(name, sub)}

    batches = index("batches")
    proposals = index("proposals")
    checks = index("native")

    def active(k, p, a):
        # A short sweep can have a direct tail. Require acceptance and actual
        # support reduction on this angle's own batch.
        col = groups[k, p][a]
        block = k, col["batch"]
        q = proposals.get(block)
        b = batches[block]
        if not q or not q["rank"] or int(q["rows"]) >= int(b["n"]) or int(b["accepted_batches"]) != 1:
            return None
        pos = int(col["position"]) - int(b["start"])
        chk = checks[block]
        assert b["pol"] == p and int(b["native_checks"]) == 1 and int(b["fallback_batches"]) == 0
        assert 0 <= pos < int(chk["count"]) == int(b["count"]) == int(q["ncols"])
        error = json.loads(chk["checked"])[pos]
        assert error <= GATES["physical"] and not json.loads(chk["failures"])
        return dict(
            active_start=b["start"],
            active_width=b["count"],
            active_position=col["position"],
            active_batch=b["index"],
            active_rank=q["rank"],
            active_rows=q["rows"],
            active_checked=error,
        )

    worst = []
    search = defaultdict(list)
    # Record all failing fit candidates and any new same-fit QR failures.
    for key, r in report.items():
        if r["variant"] not in ("w-qr", "t-qr", "s-qr"):
            continue
        name, p = key
        for g in GATES:
            if not int(r[g + "_miss"]):
                continue
            if r["variant"] != "s-qr":
                search[r["lu"]].append((key, g, None))
            auto = name[:-2].replace("switch", "main") + "auto"
            if (auto, p) in report:
                search[r["lu"]].append((key, g, auto))

    def over(c, g, threshold, summary, mini=False):
        if float(c[g]) <= threshold:
            return False
        if mini and g == "field":
            return float(c[g]) * float(summary["peak"]) / float(summary["parent_peak"]) > threshold
        return True

    for lu, items in search.items():
        full = data(OUT, lu)
        for (name, p), metric, control in items:
            r = report[name, p]
            limit = GATES[metric]
            hits = {a for a, v in full[name, p].items() if over(v, metric, limit, r)}
            if control:
                other = report[control, p]
                if (control, p) not in full:
                    full.update(data(OUT, other["lu"]))
                hits = {a for a in hits if not over(full[control, p][a], metric, limit, other)}
            if not hits:
                continue
            peak = max(sorted(hits), key=lambda a: float(full[name, p][a][metric]))
            choice = dict(
                run=name,
                reference=lu,
                variant=r["variant"],
                pol=p,
                metric=metric,
                comparison="new vs ordinary" if control else "over limit",
                control=control,
                affected=len(hits),
                peak_angle=peak,
                peak=full[name, p][peak][metric],
                angles=display(sorted(hits)),
                n=r["n"],
                degree=r["degree"],
                freq=r["freq"],
                threads=r["threads"],
            )
            options = defaultdict(list)
            for k in related[lu, p, r["variant"]]:
                s = short[k, p]
                if (
                    s["mesh"] != r["mesh"]
                    or s["threads"] != r["threads"]
                    or float(s["freq"]) != float(r["freq"])
                ):
                    continue
                group = groups[k, p]
                retained = {
                    a for a, v in group.items() if a in hits and over(v, metric, limit, s, True)
                }
                if control:
                    before = k[:-2] + "auto"
                    if (before, p) not in groups:
                        continue
                    t = short[before, p]
                    assert t["lu"] == s["lu"]

                    def passes(a):
                        v = groups[before, p][a]
                        if float(v[metric]) > limit:
                            return False
                        if (
                            metric == "field"
                            and float(v[metric]) * float(t["peak"]) / float(t["parent_peak"]) > limit
                        ):
                            return False
                        return True

                    retained = {a for a in retained if passes(a)}
                for which, observed in (
                    ("shortest", retained),
                    ("active", {a for a in retained if active(k, p, a)}),
                ):
                    if not observed:
                        continue
                    smallest = max(sorted(observed), key=lambda a: float(group[a][metric]))
                    fac = factors[k, p]
                    options[which].append(
                        (
                            len(group),
                            -len(observed),
                            k,
                            smallest,
                            int(fac.get("support_qr_attempts") or 0),
                        )
                    )
            for column in ("shortest", "active"):
                use = options[column]
                if use:
                    count, negative, k, angle, tries = min(use)
                    if column == "active":
                        choice.update(active(k, p, angle))
                    choice.update(
                        {
                            column: k,
                            column + "_count": count,
                            column + "_same_angles": -negative,
                            column + "_peak_angle": angle,
                            column + "_attempts": tries,
                            column + "_measured": groups[k, p][angle][metric],
                        }
                    )
                else:
                    choice.update(
                        {
                            column: name,
                            column + "_count": 361,
                            column + "_same_angles": len(hits),
                            column + "_peak_angle": peak,
                            column + "_attempts": None,
                            column + "_measured": choice["peak"],
                        }
                    )
            worst.append(choice)
    write("witnesses", worst)
    lines = [
        "# Smallest confirmed witnesses",
        "",
        "[Report](../README.md) · [All shortened trials](reduced.md) · [CSV with exact positions](../results/witnesses.csv) · [Complete accuracy table](accuracy.md)",
        "",
        "Every failing weighted or tight support setting appears by channel and metric. A separate row records any newly failing angle relative to ordinary auto at a fixed fit, including standard. The comparison requires at least one original failing angle and, for a regression, a previously passing control in the short run. Field witnesses must survive normalization by both the local and the original peak. The same mesh, frequency, budget and polynomial order are required.",
        "",
        "The first witness minimizes the tested angle count. The second requires an accepted, reduced QR proposal and a successful live check on the exact batch containing the indicated failing direction. A successful proposal elsewhere in the same sweep is insufficient. A single incidence can establish an operator error even when no angular compression occurs. A count of 361 denotes the original sweep, with no smaller verified match in these data. No global minimum over all boundary discretizations or order permutations is claimed.",
        "",
        "| Original | Channel | Gate | Category | Counts | Peak / angle | Shortest / count | Reduced QR / count |",
        "|---|---|---|---|---:|---|---|---|",
    ]
    for r in worst:

        def label(k):
            n = r[k + "_count"]
            if n == 361:
                return "original / 361"
            ref = short[r[k], r["pol"]]["lu"]
            angle = r[k + "_peak_angle"]
            return f"[{r[k]}](../results/subsets/columns/{ref}.csv.gz) / {n} at {angle:g}°"

        lines.append(
            f"| {r['run']} | {r['pol']} | {r['metric']} | {r['comparison']} | {r['affected']} | {fmt(r['peak'])} / {r['peak_angle']:g}° | {label('shortest')} | {label('active')} |"
        )
    save("witnesses", lines)
    print(
        len(worst),
        "failure groups",
        sum(x["shortest_count"] < 361 for x in worst),
        "with a shorter match",
    )


if __name__ == "__main__":
    collect()
