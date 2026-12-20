"""Follow the observed width-36 refit through several ordinary automatic requests."""

from config import ROOT, read
from design import audit, case, save


def main():
    # Repeat the two archived draws. The initial sample contains original row
    # 2842. This affects the probability of a refit, never the acceptance rule.
    late = next(
        j for j in read(ROOT / "plans/19-draw4.json") if j["label"] == "late36-Rw"
    )
    jobs = []
    for t in (4, 1):
        for start, width in [
            (0, 32),
            (0, 35),
            (0, 37),
            (0, 40),
            (0, 48),
            (0, 64),
            (0, 96),
            (0, 128),
            (72, 36),
        ]:
            key = f"version{t}w{width}a{start}"
            spec = case(
                key,
                late["case"],
                t,
                degree=late["degree"],
                width=width,
                start=start,
                count=361 - start,
                draws=late["draws"],
            )
            jobs.extend(audit(spec, "w", arms=("BQR" if t == 4 else "RQB")))
    save("23-version", jobs)


if __name__ == "__main__":
    main()
