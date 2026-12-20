"""Complete cost coverage for every distinct requested failure fit and larger tile controls."""

from design import PLANS, save
from extend import TIMING_ORDERS
from config import read


def plans():
    inputs = {
        "02-linux4": [("nested100t4", "s")],
        "05-hard": [("full053", "wt"), ("full093", "wt")],
        "06-large2": [("full019", "wt")],
        "06-large3": [("full020", "wt")],
        "07-checks4": [("coatSkewt4", "sw"), ("tilted60t4", "sw")],
        "15-widetile": [
            ("wideinner100", "s"),
            ("wideasymP3", "s"),
            ("widebig640", "s"),
        ],
    }
    for i, order in enumerate(TIMING_ORDERS, 1):
        records = []
        for phase, items in inputs.items():
            indexed = {r["label"]: r for r in read(PLANS / (phase + ".json"))}
            for key, letters in items:
                for fit in letters if i % 2 else letters[::-1]:
                    for arm in order:
                        name = f"{key}-{arm}{fit}"
                        capture = indexed[name]
                        assert (
                            capture["profile"] == "capture"
                            and capture["rhs"] == "auto"
                            and not capture.get("diagnostic")
                        )
                        assert (
                            capture["threads"] == 4
                            and capture["count"] == 361
                            and name in indexed[key + "-lu"]["sources"]
                        )
                        records.append(
                            dict(
                                capture,
                                label=f"time{key}r{i}-{arm}{fit}",
                                profile="plain",
                                capture=name,
                                seed=None,
                                ref=key + "-lu",
                                repeat=i,
                                sequence=order,
                                contrast=key + fit,
                            )
                        )
        previous = {
            v["label"]
            for prefix in ["primary", "tile", "extra"]
            for v in read(PLANS / f"13-{prefix}{i}.json")
        }
        assert len({v["label"] for v in records} - previous) == len(records)
        save("21-priority" + str(i), records)


if __name__ == "__main__":
    plans()
