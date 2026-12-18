"""Exploratory screen of leading HH angular widths, followed by real solver trials.

The screen looks only for leakage on inactive rows of the initial proposed basis.
It is not an accuracy test. Its denominator is from the original full audit.
"""

from config import CONTROL, RAW, environment, read, setup
from tables import write


def run():
    import numpy as np

    setup(CONTROL)
    from ghost_backend.linalg import sweep

    out = []
    for key in ["main4", "coatHigh4"]:
        label = key + "-s-auto"
        first = read(RAW / label / "worker.json")["batches"][2]
        assert first["pol"] == "HH" and first["count"] == 256
        b = np.load(RAW / label / "2-b.npy", allow_pickle=False)
        with np.load(RAW / "diagnostics" / (key + "-lu") / "scale-2.npz") as z:
            row = z["rows"]
        with np.load(RAW / (key + "-lu") / f"comparison-{label}-2.npz") as z:
            den = z["e_den"]
        for n in range(3, 257):
            item = dict(case=key, width=n)
            out.append(item)
            if sweep._auto_qr_cannot_pay(len(b), n):
                item.update(reason="cost")
                continue
            rhs = b[:, :n].copy()
            scale = np.max(abs(rhs), axis=1)
            mask = scale == 0
            scale[mask] = 1
            v = rhs / scale[:, None]
            norm = sweep._frobenius_norm(v)
            limit = min(256, int(np.ceil(sweep.AUTO_MAX_RANK_FRACTION * n)) - 1)
            q, r = sweep._sweep_qr(v, 2.0e-15 * norm, limit, {}, lambda: None)
            if q is None:
                item.update(reason="rank")
                continue
            rate = sweep._frobenius_norm(v - q @ r) / norm
            subject = (abs(q[mask] @ r) / row[mask, None]).sum(0) / den[:n]
            item.update(
                rank=q.shape[1],
                max_basis_leak=np.max(abs(q[mask]), initial=0),
                scaled_error=rate,
                peak_inactive=subject.max(),
                angle=subject.argmax(),
                reason="accepted-proposal" if rate <= 1.0e-14 else "representation",
            )
            if key == "main4" and n == 256:
                assert abs(item["peak_inactive"] / 4.16455e-12 - 1) < 1.0e-4
        a = [t for t in out if t["case"] == key and t["reason"] == "accepted-proposal"]
        print(
            key,
            len(a),
            "eligible",
            a[0],
            "first leakage above 1e-12",
            next((t for t in a if t["peak_inactive"] > 1.0e-12), None),
        )
    write("tests/prefix_screen", out)


if __name__ == "__main__":
    import subprocess
    import sys

    if "--child" in sys.argv:
        run()
    else:
        subprocess.run(
            [sys.executable, "-B", __file__, "--child"], env=environment(4, "standard"), check=True
        )
