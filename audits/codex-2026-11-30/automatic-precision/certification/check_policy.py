"""Exercise the production mesh comparator on exactly known synthetic angular fields."""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np


def rows(field):
    values = [
        dict(frequency_ghz=4.75, theta_inc_deg=float(2*i), theta_scat_deg=float(2*i),
             rcs_amp_real=float(value.real), rcs_amp_imag=float(value.imag),
             rcs_linear=float(abs(value)**2))
        for i, value in enumerate(field)
    ]
    return dict(samples=values)


def compare(base, fine, target):
    from ghost_backend.runs.quality import accuracy_target_policy, evaluate_mesh_convergence

    # Use the six limits of the studied 1e-4 policy; scale them by ten at 1e-3.
    policy = accuracy_target_policy("tight")
    policy.pop("fine_factor")
    policy.update(complex_max_limit=target, complex_rms_limit=target / 2,
                  rms_limit_db=20*target, max_abs_limit_db=100*target,
                  phase_rms_limit_deg=200*target, phase_max_limit_deg=1000*target)
    measured = evaluate_mesh_convergence(rows(base), rows(fine), **policy)
    names = ("passed", "reason", "complex_max_normalized", "complex_rms_normalized",
             "phase_max_deg", "phase_rms_deg", "rms_db", "max_abs_db")
    direct = abs(fine - base) / max(max(abs(base)), max(abs(fine)))
    np.testing.assert_allclose([max(direct), np.sqrt(np.mean(direct**2))],
                               [measured[names[2]], measured[names[3]]], rtol=1e-12)
    return {name: measured[name] for name in names}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--out", default=Path(__file__).resolve().parent, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve() / "tools" / "GHOST"))
    from ghost_backend.runs.quality import accuracy_target_policy, estimated_published_error

    rad = np.arange(180) * np.pi / 90
    # A dimensionless finite complex pattern with a known, nonzero peak of one.
    truth = (.7 + .3*np.cos(rad)) * np.exp(1j * (.3*np.sin(rad) + .2*np.cos(3*rad)))
    r = 1.5
    outputs = {"named_policy": {s: accuracy_target_policy(s) for s in ("standard", "tight")},
               "algebraic": [], "weaker_channel": [], "near_null": [], "secondary_bounds": []}
    arrays = {"truth": truth}
    for target in (1e-3, 1e-4):
        label = f"{target:.0e}"
        outputs["secondary_bounds"].append({
            "target": target,
            "db_max_bound": 20 * math.log10(1 + target/.03),
            "masked_phase_deg_bound": math.degrees(2 * math.asin(target/.06)),
        })
        for p, bias in ((1., 0.), (.25, 0.), (1., .03)):
            # Set a controlled absolute base-to-fine difference on the second pair.
            fine_offset = .45 * target / (r**p - 1)
            levels = [(1 + bias + fine_offset * r**(p*k)) * truth for k in (2, 1, 0)]
            record = {"target": target, "convergence_exponent": p, "fixed_bias": bias,
                      "refinement_ratio": r, "pairs": []}
            for channel, strength in (("VV", 1.), ("HH", .03)):
                wave = np.asarray(levels) * strength
                arrays[f"levels_{label}_{p:g}_{bias:g}_{channel}"] = wave
                for index, (base, fine) in enumerate(zip(wave[:-1], wave[1:])):
                    gate = compare(base, fine, target)
                    native_estimate = estimated_published_error(gate, r)["complex_max_normalized"]
                    true_error = float(max(abs(fine - strength * truth)) / max(abs(strength * truth)))
                    record["pairs"].append(dict(channel=channel, pair=index+1, gate=gate,
                                                reported_p1_estimate=native_estimate, true_error=true_error))
            assert all(row["gate"]["passed"] for row in record["pairs"])
            if p < 1 or bias:
                assert all(row["true_error"] > target for row in record["pairs"])
            outputs["algebraic"].append(record)
        stronger = truth.copy()
        weaker_base = .03 * truth
        weaker_fine = weaker_base.copy()
        weaker_fine[97] += 3 * target * max(abs(weaker_base))
        vg = compare(stronger, stronger, target)
        hg = compare(weaker_base, weaker_fine, target)
        pooled = max(abs(weaker_fine - weaker_base)) / max(abs(stronger))
        assert vg["passed"] and not hg["passed"] and pooled < target
        outputs["weaker_channel"].append(dict(target=target, VV=vg, HH=hg,
                                              incorrectly_pooled_delta=float(pooled)))
        arrays[f"weak_base_{label}"] = weaker_base
        arrays[f"weak_fine_{label}"] = weaker_fine

        null_base = truth.copy()
        null_fine = truth.copy()
        null_base[42] = .1 * target
        null_fine[42] = -.1 * target
        ng = compare(null_base, null_fine, target)
        assert ng["passed"] and abs(ng["phase_max_deg"]) < 1e-8
        outputs["near_null"].append(dict(target=target, gate=ng, flipped_angle_deg=84,
                                         actual_flipped_phase_deg=180))
        arrays[f"null_base_{label}"] = null_base
        arrays[f"null_fine_{label}"] = null_fine
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "policy-results.json").write_text(json.dumps(outputs, indent=2, allow_nan=False)+"\n")
    np.savez_compressed(args.out / "synthetic_fields.npz", **arrays)


if __name__ == "__main__":
    main()
