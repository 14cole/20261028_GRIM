"""Use an airfoil check to validate both auxiliary dense-reference storage paths."""

import numpy as np

from campaign import ari
from config import RAW, read
from design import audit, save
from tables import write


def make():
    return save(
        "00-storage",
        [
            j
            for t in ("memory", "split", "mapped")
            for j in audit(dict(ari(1), key="storage" + t, storage=t), ["s-auto"])
        ],
    )


def run():
    jobs = make()
    if not all((RAW / j["label"] / "done.json").is_file() for j in jobs):
        return
    cols = []
    for j in jobs:
        name = j["label"]
        baseline = name.replace("split", "memory").replace("mapped", "memory")
        a, b = (read(RAW / x / "worker.json") for x in (baseline, name))
        out = dict(run=name, baseline=baseline, field_match=a["field_sha"] == b["field_sha"])

        def field_of(k):
            v = np.load(RAW / k / "fields.npy", allow_pickle=False)
            assert v.shape == (361, 2) and np.isfinite(v).all()
            return v

        x0, x1 = field_of(baseline), field_of(name)
        assert out["field_match"] == np.array_equal(x0, x1)
        split = name.replace("mapped", "split")
        out["vs_split_identical"] = np.array_equal(x1, field_of(split)) if "mapped" in name else None
        if "mapped" in name:
            assert out["vs_split_identical"]
        for i, pol in enumerate(("VV", "HH")):
            v = abs(x0[:, i] - x1[:, i]) / abs(x0[:, i]).max()
            out[pol + "_field_changed"] = np.count_nonzero(v)
            out[pol + "_peak"] = v.max()
            assert v.max() <= 1e-10
        for field in ("mesh", "rhs", "solution"):
            out[field + "_match"] = [v[field] for v in a["batches"]] == [v[field] for v in b["batches"]]
        if j["profile"] == "lu":
            for ix in range(4):

                def combined(label):
                    path = RAW / label
                    return np.load(
                        path / f"comparison-{label[:-3]}-s-auto-{ix}.npz", allow_pickle=False
                    )

                with combined(name) as x, combined(baseline) as y:
                    assert x.files == y.files
                    for k in x.files:
                        col = k + "_match"
                        out[col] = out.get(col, True) and np.array_equal(x[k], y[k])
        assert all(v for k, v in out.items() if k.endswith("_match") and k != "field_match")
        cols.append(out)
    write("tests/storage", cols)
    print([(r["run"], [k for k, v in r.items() if k.endswith("_match") and not v]) for r in cols])


if __name__ == "__main__":
    run()
