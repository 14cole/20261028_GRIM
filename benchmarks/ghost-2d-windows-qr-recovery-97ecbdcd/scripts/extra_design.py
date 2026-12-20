"""Follow-up controls for nominal constraints, with all ordinary limits still enabled."""

from design import case, audit, capture, save, SEED


def extra():
    for t in (1, 4):
        jobs = []
        for i in (100, 200, 400):
            spec = case(f"off{i}t{t}", f"n5_{i}", t, seed=SEED, diagnostic=i == 400)
            jobs += audit(spec, "", direct="ws")
        jobs += audit(
            case(f"offhalf{t}", threads=t, freq=0.5, width=128, seed=SEED),
            "",
            direct="w",
        )
        jobs += audit(
            case(f"offtile{t}", threads=t, tiles=True, seed=SEED), "", direct="s"
        )
        save(f"14-direct{t}", jobs)
    controls = []
    for name, p, key in (
        ("coatSkew", 3, "asymP3"),
        ("n5_100", 1, "inner100"),
        ("coatN640", 1, "big640"),
    ):
        spec = case("wide" + key, name, 4, degree=p, tiles=True, seed=SEED)
        controls += audit(spec, "s", extra=[capture(spec, "R", "s", "off")])
    save("15-widetile", controls)
    # Same published F032 mesh and entire angle grid. Keep the fit fixed; alter only the grouping.
    versions = []
    for t in (1, 4):
        for width in (128, 192, 256):
            spec = case(
                f"boundary{t}w{width}",
                "coatHighN56",
                t,
                degree=3,
                width=width,
                seed=SEED,
            )
            versions += audit(spec, "w", direct="w")
    save("16-near", versions)
    # Deliberately separate random sample selection from the deterministic support operation.
    replicas = []
    for seed in (39292577, 545777, 928415123, 5131112):
        for k, n, p, f in (
            ("s5", "coatSkew", 3, 1.0),
            ("s32", "coatHighN56", 3, 1.0),
            ("s100", "n5_100", 1, 1.0),
        ):
            spec = case(k + "v" + str(seed), n, 4, freq=f, degree=p, seed=seed)
            replicas += audit(spec, "w")
    save("17-seeds", replicas)


if __name__ == "__main__":
    extra()
