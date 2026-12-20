"""Probe automatic routing just below the 32-column F005 control."""

from config import ROOT, read
from design import audit, case, save

if __name__ == "__main__":
    spec = next(
        v for v in read(ROOT / "plans/19-draw4.json") if v["label"] == "late36-Rw"
    )
    jobs = []
    # The candidate retained rank 13 at width 32. Straddle twice that rank
    # and also test a clearly smaller nominal request.
    for t, widths in ((4, (16, 26, 27, 31)), (1, (16, 27))):
        for w in widths:
            x = case(
                f"version{t}w{w}a0",
                spec["case"],
                t,
                degree=spec["degree"],
                width=w,
                draws=spec["draws"],
            )
            jobs.extend(audit(x, "w", arms="RQB" if t == 4 else "BQR"))
    save("25-small", jobs)
