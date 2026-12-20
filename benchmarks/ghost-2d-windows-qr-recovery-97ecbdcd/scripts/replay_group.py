"""Run only the exact planned batches for one or more archived groups in a prepared lab."""

import argparse
import msvcrt
from config import RAW, ROOT, read
from runner import run
from audit import collect

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", nargs="+")
    parser.add_argument(
        "--request", choices=["full", "shortest", "active", "all"], default="all"
    )
    args = parser.parse_args()
    archive = read(ROOT / "requests.json")
    cases = {s.upper() for s in args.ids}
    if not cases <= {r["id"] for r in archive}:
        raise SystemExit("Use a group from F001 through F136")
    chosen = {}
    for row in archive:
        if row["id"] in cases and (
            args.request == "all" or args.request == row["request"]
        ):
            chosen[row["key"]] = row["plan"]
    with (RAW / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for key, plan in chosen.items():
            path = ROOT / "plans" / (plan + ".json")
            ref = next(x for x in read(path) if x["label"] == key + "-lu")
            labels = [*ref["sources"], ref["label"]]
            run(path, labels)
    subset = ROOT / "replayed" / ("-".join(sorted(cases)) + "-" + args.request)
    info = collect(set(chosen), subset)
    for r in info["failure_groups"]:
        if r["id"] in cases:
            print(
                r["id"],
                r["request"],
                r["pol"],
                r["metric"],
                "B/Q/R channel counts",
                r["B_miss"],
                r["Q_miss"],
                r["R_miss"],
                "historical overlap",
                r["R_reproduced"],
            )
    print("Subset stored under", subset.name)
