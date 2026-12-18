"""Check short recorded-draw replays without loading the solver or NumPy."""

import argparse
import hashlib
import json
from collections import defaultdict

from rollup import save
from tables import OUT, read_table, write
from verify import GATES, ROOT, audit, close, read, unique

DEST = OUT / "replay" / "windows"


def check_windows(create=False):
    runs, stats = audit(DEST)
    version = hashlib.sha256(
        (ROOT / "scripts" / "seed_sampling.py").read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    spec = {v["label"]: v for v in read(ROOT / "plans" / "replay" / "windows.json")}
    assert set(runs) == set(spec)
    active = defaultdict(list)
    for r in read_table("assembly", DEST):
        k = r["run"]
        assert r["driver"] == version
        rows = json.loads(r["rows"])
        assert len(rows) == len(set(rows)) == 64 and r["contains"] == str(2842 in rows)
        assert int(r["event"]) == len(active[k])
        if not active[k]:
            assert (2842 in rows) == (spec[k]["draw"] == "include")
        active[k].append(r)
    brief = unique("summary", "run", DEST)
    sections = unique("batches", "run pol start", DEST)
    assert all(
        int(r["input_columns"]) == int(runs[r["run"]]["angles"]) for r in read_table("factors", DEST)
    )
    original = defaultdict(dict)
    for r in read_table("dense/coatSkewP3-lu"):
        original[r["pol"]][float(r["angle"])] = complex(float(r["real"]), float(r["imag"]))
    peaks = {p: max(map(abs, v.values())) for p, v in original.items()}
    failed = defaultdict(list)
    for r in read_table("checks", DEST):
        if r["would_rebuild"] != "True":
            continue
        assert r["role"] == "inverse" and float(r["maximum"]) > float(r["limit"])
        assert int(r["responsible"]) in json.loads(active[r["run"]][0]["rows"])
        failed[r["run"]].append(r)
    tallies = defaultdict(list)
    for name, x in runs.items():
        assert x["parent"] == "coatSkewP3" and x["n"] == "4500"
        if x["profile"] != "lu":
            continue
        for row in read_table("columns/" + name, DEST):
            p, k = row["pol"], row["run"]
            z = complex(float(row["real"]), float(row["imag"]))
            tallies[k, p].append(abs(z - original[p][float(row["angle"])]) / peaks[p])
    result = []
    for k, j in spec.items():
        if j["profile"] == "lu":
            continue
        v = runs[k]
        n = int(v["angles"])
        fail = failed[k]
        assert len(fail) + 1 == len(active[k])
        for p in ("VV", "HH"):
            exact = tallies[k, p]
            assert len(exact) == n
            close(max(exact), stats[k, p]["vs_original"])
            assert sum(d > GATES["field"] for d in exact) == int(stats[k, p]["original_miss"])
        entry = fail[0] if fail else None
        if entry:
            b = sections[k, ("VV", "HH")[int(entry["target"])], entry["start"]]
            assert float(b["before"]) > float(b["after"])
        hit = dict(
            trigger_start=entry["start"] if entry else "",
            trigger_local=entry["local"] if entry else "",
            prior_basis=entry["retained"] if entry else "",
            rebuild=len(fail),
        )
        y = [r for key, r in sections.items() if key[0] == k and key[1] == "HH"]
        retry = sum(int(a["fallback_columns"]) for a in y)
        if retry:
            for b in y:
                if int(b["fallback_columns"]):
                    direct = sections[k.rsplit("-", 1)[0] + "-off", "HH", b["start"]]
                    assert int(b["fallback_columns"]) == int(b["count"])
                    assert b["solution"] == direct["solution"] and b["after"] == direct["after"]
        result.append(
            dict(
                run=k,
                order=v["order"],
                width=j["width"],
                angles=n,
                draw=j["draw"],
                variant=j["variant"],
                **hit,
                retry=retry,
                accepted=sum(int(r["accepted_batches"]) for r in y),
                physical=int(brief[k,]["p_miss"]),
                equilibrated=int(brief[k,]["e_miss"]),
                field_own=int(brief[k,]["field_miss"]),
                field_full=int(brief[k,]["field_miss_parent_LU"]),
            )
        )
    if create:
        write("outcome", result, DEST)
    assert list(read_table("outcome", DEST)) == [{k: str(v) for k, v in row.items()} for row in result]
    print("Verified", len(result), "reduced recorded-draw captures.")
    if not create:
        return
    lines = [
        "# Short replays for the recorded validation samples",
        "",
        "[Mechanism](../REBUILD.md) · [Checks](../results/replay/windows/checks.csv) · [Assembly events](../results/replay/windows/assembly.csv) · [All columns by reference](../results/replay/windows/columns)",
        "",
        "The grid starts at the number after start and uses the count after x, in consecutive degrees. Omit and include refer to the original validation sample and row 2842. Each trial uses the same skewed P3 mesh at 1 GHz with four threads. The change column is the batch position where the operator was rebuilt. Prior shows how many basis vectors existed immediately before that solve when available. Retry counts HH columns retried as a complete batch. The P, E and F columns count both polarizations against this short request’s independent LU. The second field count compares the output with the archived full-grid LU at identical directions, using that channel’s full-grid peak.",
        "",
        "| Capture | Grid | Width | Draw | Change | Prior | Retry | P / E / F | Full F |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for x in result:
        lines.append(
            f"| {x['run']} | {x['order']} | {x['width']} | {x['draw']} | {x['trigger_start'] or '—'} | {x['prior_basis'] or '—'} | {x['retry']} | {x['physical']} / {x['equilibrated']} / {x['field_own']} | {x['field_full']} |"
        )
    save("version-windows", lines)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    cli = argparse.ArgumentParser()
    cli.add_argument("--create", action="store_true")
    check_windows(cli.parse_args().create)
