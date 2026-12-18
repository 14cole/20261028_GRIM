"""Rebuild the self-contained local inspector from exact four-thread column values."""

import json

from tables import OUT, read_table


def write_page(source=OUT):
    data = {}
    for case in ["main4", "switch4"]:
        for r in read_table("columns/" + case + "-lu", source):
            k = r["run"].split("-", 1)[1]
            if k.split("-")[-1] not in ("off", "qr", "auto"):
                continue
            vals = data.setdefault(k, {}).setdefault(r["pol"], [])
            assert len(vals) == int(r["position"]) == int(r["angle"])
            vals.append(
                [float(r[z]) for z in ("physical", "equilibrated", "field", "retained_e", "operator_e")]
            )
    assert (
        len(data) == 9
        and all(len(v) == 361 for o in data.values() for v in o.values())
        and sum(map(len, data.values())) == 18
    )
    tpl = (OUT.parent / "scripts" / "explorer.html").read_text(encoding="utf8")
    out = OUT.parent / "ANGLE-INSPECTOR.html"
    text = tpl.replace("%%VALUES%%", json.dumps(data, allow_nan=False, separators=(",", ":")))
    assert "%%" not in text
    out.write_bytes(text.encode())
    print(out.name, out.stat().st_size)


if __name__ == "__main__":
    write_page()
