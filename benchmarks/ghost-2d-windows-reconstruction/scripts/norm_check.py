"""Explain dense-reference misses on fixed direct vectors using the H-matrix sample metric.

No RNG changes, no replacement acceptance rule. Reconstruct the recorded stratified
draws outside the solver checks, using the same mesh tree and its actual permutation.
"""

import sys
from pathlib import Path

import numpy as np
from common import OUT, ROOT, load, write
from fields import hash_field, read, table


def save(path, first, residual):
    """Private all-row residuals from the seven repeat dense audits."""
    dest = path.with_suffix(".npy")
    if not first:
        assert not dest.exists()
        buf = np.lib.format.open_memmap(
            dest, mode="w+", dtype=np.complex128, shape=(len(residual), 361)
        )
    else:
        buf = np.load(dest, mmap_mode="r+", allow_pickle=False)
    buf[:, first : first + residual.shape[1]] = residual
    del buf


class Compare:
    def __init__(self, case, out):
        self.out = out
        self.case = case
        self.index = 0
        self.records = []
        self.replays = []
        self.direct = OUT / f"capture-{case}-direct"
        self.dense = OUT / f"audit-rows-{case}"
        assert load(self.dense / "done.json")["profile"] == "audit-+direct"
        assert (
            load(self.dense / "spec.json")
            == load(self.direct / "spec.json")
            == load(out / "spec.json")
        )

    def __call__(self, f, b, x, record):
        from experiment import generation
        from ghost_backend.compressed.hmatrix import _validation_rows

        assert type(f).__name__ == "HMatrixFactor"
        assert generation(f) == record["after"] == record["before"]
        pol, first = divmod(self.index, 361)
        assert pol in (0, 1) and first == record["start"]
        n, count = x.shape
        sl = slice(first, first + count)
        assert record["angles"] == list(range(first, first + count))
        channel = ["VV", "HH"][pol]

        def sample(file):
            return np.load(file, mmap_mode="r", allow_pickle=False)[:, sl]

        def old(key):
            return sample(self.direct / f"channel-{pol}-{key}.npy")

        assert np.array_equal(x, old("x")) and np.array_equal(b, old("b"))
        f.checkpoint()
        assert np.array_equal(b - f.a @ x, old("r"))
        residual = sample(self.dense / f"row-profile-{pol}.npy")
        assert np.isfinite(residual).all()
        a = f.a
        natural = a.order[a.sample_rows]
        locations = {}
        for mode in (
            "direct",
            "stock",
            "compact",
            "balance",
            "orthogonal",
            "refine",
            "twice-refine",
            "probe",
            "metric",
        ):
            if mode == "metric":
                seed = a.validation_seed
                total = len(a.sample_rows)
            else:
                source = OUT / f"capture-{self.case}-{mode}"
                m = load(source / "meta.json")["compressed_factors"][pol]["compressed"]
                assert (
                    m["operator"] == "hmatrix" and m["validation_sampling"] == "stratified_random"
                )
                seed = m["validation_seed"]
                total = m["sampled_rows"]
            assert total == len(a.sample_rows)
            indices = a.order[_validation_rows(a.tree, total, np.random.default_rng(seed))]
            if mode == "metric":
                assert np.array_equal(indices, natural)
            locations[mode] = (seed, indices)
        selected = {k: np.empty(count) for k in locations}
        for start in range(0, count, 16):
            f.checkpoint()
            part = slice(start, min(start + 16, count))
            xx, bb = x[:, part], b[:, part]
            mag = abs(residual[:, part])
            rows, den = f._dimensionless_denominator(xx, bb)
            physical = mag / np.maximum(
                a.operator_norm * np.max(abs(xx), axis=0) + np.max(abs(bb), axis=0), 1e-300
            )
            scaled = mag * rows[:, None] / den
            metric = np.maximum(physical, scaled)
            for mode, (_, ids) in locations.items():
                selected[mode][part] = metric[ids].max(axis=0)
            actual = f.sampled_errors(xx, bb)
            full = metric.max(axis=0)
            assert np.isfinite(metric).all() and np.isfinite(actual).all()
            assert (selected["metric"][part] <= full).all()
            for j, angle in enumerate(range(first + part.start, first + part.stop)):
                self.records.append(
                    dict(
                        case=self.case,
                        pol=channel,
                        angle=angle,
                        n=n,
                        physical=float(physical[:, j].max()),
                        dimensionless=float(scaled[:, j].max()),
                        maximum=float(full[j]),
                        worst_row=int(metric[:, j].argmax()),
                        rows_above=int(np.sum(metric[:, j] > 1e-12)),
                        exact_sampled=float(actual[j]),
                        sampled_in_dense=float(selected["metric"][start + j]),
                        direct_draw_in_dense=float(selected["direct"][start + j]),
                    )
                )
        for mode, (seed, indices) in locations.items():
            v = selected[mode]
            self.replays.append(
                dict(
                    case=self.case,
                    pol=channel,
                    draw_from=mode,
                    seed=seed,
                    rows=len(indices),
                    start=first,
                    columns=count,
                    maximum=float(v.max()),
                    fails=int(np.sum(v > 1e-12)),
                    worst=first + int(v.argmax()),
                )
            )
        assert generation(f) == record["after"]
        self.index += count
        write(self.out / "metrics.json", self.records)
        write(self.out / "draws.json", self.replays)


def main(dest):
    runs = []
    observations = []
    draws = []
    for label, mode, case, profile in load(ROOT.parent / "metric-checks.json"):
        folder = OUT / label
        spec, _, field, meta = read(folder)[0]
        info = load(folder / "done.json")
        assert mode == info["mode"] == "direct" and case == info["case"] == "geometry-" + spec
        assert profile == info["profile"] == "metric"
        assert meta["quality_gate"]["passed"] and meta["linear_backend"] == "cpu_hmatrix"
        assert np.array_equal(field, read(OUT / f"capture-{spec}-direct")[0][2])
        runs.append(
            dict(
                run=label,
                case=spec,
                wall_s=info["seconds"],
                peak_MiB=info["peak_MiB"],
                field_sha256=hash_field(field),
            )
        )
        observations.extend(load(folder / "metrics.json"))
        draws.extend(load(folder / "draws.json"))
    table(dest / "metric_controls.csv", runs)
    table(dest / "metric_columns.csv", observations)
    table(dest / "metric_draws.csv", draws)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
