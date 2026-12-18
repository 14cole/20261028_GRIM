"""Resolve field-limit crossings into an off-path error and an angular increment."""

import numpy as np

from config import FIELD, POL, RAW, ROOT, read
from extract import fields
from tables import write


def compare(left, right, off, lu):
    desc = read(RAW / left / "input.json")
    assert all(read(RAW / x / "input.json") == desc for x in (right, off, lu))
    ordinary, r, d, y = [fields(k) for k in (left, right, off, lu)]
    summaries = []
    crossings = []
    for pi, p in enumerate(POL):
        denom = np.max(abs(y[:, pi]))
        assert denom > 0
        a, b, e = [(z[:, pi] - y[:, pi]) / denom for z in (ordinary, r, d)]
        misses = [abs(z[:, pi] - y[:, pi]) / denom > FIELD for z in (ordinary, r, d)]
        aa, bb, ee = misses
        first = (~aa) & bb
        fixed = aa & (~bb)
        i = 0
        for k in np.flatnonzero(first | fixed):
            # Direct solve and QR may round differently. This decomposition
            # attributes their measured complex difference, not an exact error bound.
            delta = a[k] - e[k]
            prod = float(np.real(delta * np.conj(e[k])))
            scale = abs(delta) * abs(e[k])
            cosine = float(prod / scale) if scale > 0 else None
            crossings.append(
                dict(
                    control=left,
                    candidate=right,
                    direct=off,
                    lu=lu,
                    pol=p,
                    position=k,
                    angle=desc["angles"][k],
                    new_miss=bool(first[k]),
                    direct_miss=bool(ee[k]),
                    direct_error=abs(e[k]),
                    ordinary_error=abs(a[k]),
                    support_error=abs(b[k]),
                    direct_re=e[k].real,
                    direct_im=e[k].imag,
                    auto_increment_re=delta.real,
                    auto_increment_im=delta.imag,
                    support_increment_re=(b[k] - e[k]).real,
                    support_increment_im=(b[k] - e[k]).imag,
                    ordinary_cosine=cosine,
                )
            )
            if first[k] and prod < 0:
                i += 1
        summaries.append(
            dict(
                control=left,
                candidate=right,
                direct=off,
                lu=lu,
                pol=p,
                direct_miss=ee.sum(),
                ordinary_miss=aa.sum(),
                support_miss=bb.sum(),
                new_miss=first.sum(),
                cleared=fixed.sum(),
                new_also_direct=(first & ee).sum(),
                new_against_direct=i,
                direct_peak=max(abs(e)),
                ordinary_peak=max(abs(a)),
                support_peak=max(abs(b)),
                max_auto_change=max(abs(a - e)),
                max_support_change=max(abs(b - e)),
                same_as_direct_miss_set=np.array_equal(ee, bb),
            )
        )
    return summaries, crossings


def run():
    summaries = []
    crossings = []
    jobs = [
        j
        for plan in sorted((ROOT / "plans").glob("*.json"))
        for j in read(plan)
        if j["profile"] == "lu" and (RAW / j["label"] / "done.json").exists()
    ]
    by_run = {name: j["label"] for j in jobs for name in j["sources"]}
    for k in by_run:
        if not k.endswith("-qr"):
            continue
        suffix = k[:-2].replace("switch", "main")
        control = suffix + "auto"
        off = suffix + "off"
        if control not in by_run or off not in by_run:
            continue
        lu = by_run[control]
        if by_run[k] != lu:
            assert np.array_equal(fields(by_run[k]), fields(lu))
        a, b = compare(control, k, off, lu)
        summaries.extend(a)
        crossings.extend(b)
    write("field_interactions", summaries)
    write("field_crossings", crossings, zipped=True)
    print(len(summaries), "channels", len(crossings), "crossings")


if __name__ == "__main__":
    run()
