"""Repeat recorded validation draws without choosing rows, thresholds, outcomes or solver modes."""

from design import audit, case, save
from config import PHASE4
from tables import read_table


def prepare():
    previous = PHASE4 / "windows-qr-9031e3af" / "results"
    specific = {
        r["run"]: int(r["validation_seed"])
        for r in read_table("factors", previous)
        if r["run"] in {"coatHighN96P3-w-qr", "coatSkewP3-w-qr"}
    }
    kits = [("omit", 5475402387370179783), ("include", 4301725588168052841)]
    checks = (previous.parent / "scripts" / "seed_sampling.py").read_text(
        encoding="utf-8-sig"
    )
    for v in (5475402387370179783, 4301725588168052841, 4318624578852667525):
        assert str(v) in checks
    for t in (4, 1):
        jobs = []
        for name, start in kits:
            spec = case(
                name + str(t),
                "coatSkew",
                t,
                degree=3,
                draws=[start, 4318624578852667525],
            )
            jobs += audit(spec, "w", direct="w")
        if t == 4:
            jobs += audit(
                case(
                    "prev53",
                    "coatHighN96",
                    4,
                    degree=3,
                    draws=[specific["coatHighN96P3-w-qr"]],
                ),
                "w",
            )
            jobs += audit(
                case(
                    "prev5",
                    "coatSkew",
                    4,
                    degree=3,
                    draws=[specific["coatSkewP3-w-qr"]],
                ),
                "w",
            )
            jobs += audit(
                case(
                    "late36",
                    "coatSkew",
                    4,
                    degree=3,
                    width=36,
                    draws=[kits[1][1], 4318624578852667525],
                ),
                "w",
                direct="w",
            )
        save(f"19-draw{t}", jobs)


if __name__ == "__main__":
    prepare()
