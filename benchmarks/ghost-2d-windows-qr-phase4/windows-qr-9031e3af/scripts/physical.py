"""Physical checks independent of algebraic acceptance. Coated circular-cylinder
series from per-order interface equations and same-boundary square mesh refinement.
"""

import os

import numpy as np
from scipy import special as sf

from config import CONTROL, POL, RAW, environment, read, setup
from extract import fields
from tables import write

C = 299792458.0


def amplitude(p, eps, mu, freq, order, r_outer=0.05, r_inner=0.04):
    # Harmonics for exp(+i wt). External incident J, outgoing H^(2).
    # The two independent coating coefficients multiply J and Y.
    # Solve for all three coefficients per order, with column scaling.
    k = 2 * np.pi * freq * 1.0e9 / C
    m = np.sqrt(eps * mu)
    u = k * r_outer
    v = m * u
    b = m * k * r_inner
    derivative = int(p == "VV")
    scale = m / (eps if p == "VV" else mu)
    weighted = []
    for n in range(-order, order + 1):
        system = np.array(
            [
                [sf.hankel2(n, u), -sf.jv(n, v), -sf.yv(n, v)],
                [sf.h2vp(n, u), -scale * sf.jvp(n, v), -scale * sf.yvp(n, v)],
                [0, sf.jvp(n, b, derivative), sf.yvp(n, b, derivative)],
            ],
            complex,
        )
        incident = np.array([-sf.jv(n, u), -sf.jvp(n, u), 0.0], complex)
        col_norm = np.max(np.abs(system), axis=0)
        solution = np.linalg.solve(system / col_norm, incident) / col_norm
        assert np.max(abs(system @ solution - incident)) <= 2.0e-14
        weighted.append(solution[0] * (-1) ** n)
    # Conversion to the stored GHOST layer-potential amplitude.
    return -4j * sum(weighted)


def references():
    os.environ.update(environment(1, "standard"))
    setup(CONTROL)
    from ghost_backend.validation.cylinder import sigma_coated_pec_cylinder

    out = []
    for case in ("circle", "circleMag"):
        mu = 1.3 - 0.02j if case == "circleMag" else 1.0 + 0j
        eps = 2.8 - 0.06j
        for i, p in enumerate(POL):
            values = [amplitude(p, eps, mu, 1.0, n) for n in (12, 18, 24, 32, 40)]
            reference = values[-1]
            assert np.isfinite(reference) and abs(reference) > 0
            change = max(abs(a - reference) for a in values[-4:]) / abs(reference)
            assert change < 3.0e-15
            sigma = abs(reference) ** 2 / (4 * 2 * np.pi * 1.0e9 / C)
            existing = sigma_coated_pec_cylinder(0.04, 0.05, eps, mu, 1.0e9, ("TE", "TM")[i])
            assert abs(existing - sigma) < 2.0e-14 * sigma
            out.append(
                dict(
                    case=case,
                    pol=p,
                    idx=i,
                    eps_real=eps.real,
                    eps_imag=eps.imag,
                    mu_real=mu.real,
                    mu_imag=mu.imag,
                    real=reference.real,
                    imag=reference.imag,
                    sigma_m=sigma,
                    independent_width_m=existing,
                    relative_spread=change,
                    order_12_error=abs(values[0] - reference) / abs(reference),
                )
            )
    return out


def circular(refs):
    rows = []
    for ref in refs:
        case = ref["case"]
        p = ref["pol"]
        i = ref["idx"]
        exact = complex(ref["real"], ref["imag"])
        prev = {}
        for count in (64, 128, 256, 512, 1024):
            key = case + f"N{count}"
            audit = read(RAW / (key + "-lu") / "worker.json")
            desc = read(RAW / (key + "-lu") / "input.json")
            assert desc["frequency_GHz"] == 1 and desc["degree"] == 1
            assert tuple(map(float, desc["dielectrics"][0][1:5])) == tuple(
                ref[k] for k in ("eps_real", "eps_imag", "mu_real", "mu_imag")
            )
            for label in [key + "-lu", *audit["job"]["sources"]]:
                v = fields(label)[:, i]
                job = read(RAW / label / "worker.json")
                x = job["job"]
                mode = x["variant"] if x["profile"] == "capture" else "LU"
                complex_error = abs(v - exact) / abs(exact)
                width_error = abs(abs(v) ** 2 / abs(exact) ** 2 - 1)
                assert np.isfinite(complex_error).all() and len(v) == 361
                delta = complex_error.max()
                row = dict(
                    run=label,
                    case=case,
                    pol=p,
                    variant=mode,
                    m=count,
                    n=job["dofs"],
                    backend=job["backend"],
                    relative_complex_max=delta,
                    worst_angle=complex_error.argmax(),
                    relative_complex_rms=np.sqrt(np.mean(complex_error**2)),
                    relative_width_max=width_error.max(),
                    magnitude_spread=np.ptp(abs(v)) / abs(exact),
                    degree_error_max=np.max(abs(np.angle(v / exact, deg=True))),
                    phase_order=np.log2(prev[mode] / delta) if mode in prev else None,
                )
                prev[mode] = delta
                rows.append(row)
    return rows


def refinement():
    cases = {
        120: "mesh120",
        160: "mesh160",
        240: "mesh240",
        320: "mesh320",
        400: "mesh400",
        440: "mesh440",
        480: "main4",
        520: "mesh520",
        600: "mesh600",
        640: "dense640",
        720: "dense720",
        800: "dense800",
        960: "dense960",
    }
    rows = []
    for ix, p in enumerate(POL):
        result = {}
        for n, key in cases.items():
            lab = key + "-lu"
            w = read(RAW / lab / "worker.json")
            desc = read(RAW / lab / "input.json")
            assert [int(a[1]) for a in desc["settings"]] == [n, n]
            assert desc["dielectrics"] == [["1", "2.8", "-0.06", "1.0", "0.0"]]
            result[n] = fields(lab)[:, ix]
            assert w["job"]["degree"] == 1 and w["job"]["freq"] == 1
        finest = result[960]
        last = None
        for n, key in cases.items():
            lab = key + "-lu"
            w = read(RAW / lab / "worker.json")
            delta = result[n] - finest
            row = dict(
                run=lab,
                pol=p,
                per_side=n,
                n=w["dofs"],
                ref="dense960-lu",
                peak_vs_finest=max(abs(delta)) / max(abs(finest)),
                l2_vs_finest=np.linalg.norm(delta) / np.linalg.norm(finest),
                width_vs_finest=max(abs(abs(result[n]) ** 2 - abs(finest) ** 2))
                / max(abs(finest)) ** 2,
                inclusive_endpoint_gap=abs(result[n][0] - result[n][-1]) / max(abs(result[n])),
                previous=last,
                previous_gap=max(abs(result[n] - result[last])) / max(abs(result[n])) if last else None,
            )
            if n in (480, 640, 960):
                row["doubling_order"] = np.log2(
                    max(abs(result[n // 4] - result[n // 2])) / max(abs(result[n // 2] - result[n]))
                )
            rows.append(row)
            last = n
    return rows


if __name__ == "__main__":
    refs = references()
    write("physics/series", refs)
    write("physics/polygon", circular(refs))
    write("physics/refinement", refinement())
