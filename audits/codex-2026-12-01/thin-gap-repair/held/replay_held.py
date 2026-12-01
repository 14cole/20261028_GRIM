"""Hold the full mesh fixed and independently replace each dispatched thin-gap block.

Usage: GRIM_ROOT=/path/to/solver python replay_held.py /path/to/claude/audits \
         5 8 reference /path/to/out/held5ref
The source audit scripts and field references are the files at Claude 5258c06.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audits", type=Path)
    parser.add_argument("ppw", type=int)
    parser.add_argument("layers", type=int)
    parser.add_argument("quadrature", choices=("candidate", "reference"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audits = args.audits.resolve()
    sys.path[:0] = [
        str(audits / "claude-2026-11-30/survey-rebuttal"),
        str(audits / "claude-2026-11-29/discretization-study"),
        str(audits / "claude-2026-12-01/guard-review"),
        str(Path(os.environ["GRIM_ROOT"]) / "tools/GHOST"),
    ]
    import bodies
    import methods
    import multi
    import pairs as independent
    from ghost_backend.twod.assembly import thin_gap
    from ghost_backend.twod.assembly.native import near

    original = thin_gap.thin_gap_moments
    calls = []

    def checked(obs, src, k, obs_normal_deriv, **kwargs):
        record = {"k": [k.real, k.imag], "observer_derivative": bool(obs_normal_deriv),
                  "degree": int(kwargs.get("degree", thin_gap.DEGREE)), "pairs": len(obs[0])}
        calls.append(record)
        if args.quadrature == "candidate":
            return original(obs, src, k, obs_normal_deriv, **kwargs)
        size = record["degree"] + 1
        blocks = original(obs, src, k, obs_normal_deriv, **kwargs)
        result = np.empty_like(blocks)
        record["checks"] = []
        for i in range(len(result)):
            row = dict(zip(("o0", "o1", "on", "s0", "s1", "sn"),
                           (a[i] for a in (*obs, *src))))
            row.update(k=k, deriv_obs=obs_normal_deriv)
            low = independent.reference(row, order=16, extra=0)[:, :size, :size]
            high = independent.reference(row, order=24, extra=3)[:, :size, :size]
            def discrepancy(a):
                return np.linalg.norm((a - high).reshape(2, -1), axis=1) / np.maximum(
                    np.linalg.norm(high.reshape(2, -1), axis=1), 1e-300)
            spread = discrepancy(low)
            if np.max(spread) > 1e-11:
                raise ArithmeticError(f"independent quadrature levels disagree {spread}")
            record["checks"].append({
                "reference_relative_spread": spread.tolist(),
                "candidate_relative_block_error": discrepancy(blocks[i]).tolist(),
                "obs": [row["o0"].tolist(), row["o1"].tolist()],
                "src": [row["s0"].tolist(), row["s1"].tolist()],
            })
            result[i] = high
        return result

    thin_gap.thin_gap_moments = checked
    try:
        chains, media = bodies.held()
        text = multi.geo(chains, media, fixed=(1 / args.ppw, args.layers), ghz=3)
        t0 = time.perf_counter()
        result = methods.ghost(text, 3.0, np.arange(0., 360., 2.),
                               threads=1, factorization="dense", basis_order=3)
        seconds = time.perf_counter() - t0
    finally:
        thin_gap.thin_gap_moments = original
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.with_suffix(".geo").write_text(text)
    np.savez(args.output.with_suffix(".npz"), TE=result["TE"], TM=result["TM"])
    rec = {"mode": args.quadrature, "ppw": args.ppw, "layers": args.layers,
           "threads": 1, "native": bool(near.available()), "job_seconds": seconds,
           "info": result["info"], "calls": calls, "field_comparisons": {}}
    against = {
        "published_nystrom": audits / "claude-2026-11-30/survey-rebuttal/results/b/top_held_3.npz",
        "fine_galerkin": audits / "claude-2026-11-30/survey-rebuttal/results/b/ref_held_3_g8.npz",
        "archived_all_frame": audits / (
            f"claude-2026-12-01/guard-review/results/held_{args.ppw}_{args.layers}_allpair.npz"),
    }
    for tag, path in against.items():
        with np.load(path) as ref:
            rec["field_comparisons"][tag] = {
                pol: float(np.max(abs(result[pol] - ref[pol])) / np.max(abs(ref[pol])))
                for pol in ("TE", "TM")
            }
    args.output.with_suffix(".json").write_text(json.dumps(rec, indent=2, default=str) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k != "calls"}, default=str))


if __name__ == "__main__":
    main()
