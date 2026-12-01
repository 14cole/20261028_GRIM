"""Fixed-mesh end-to-end comparative timing on parallel lossy dielectric strips."""
import argparse
import json
import os
import sys
import time
from pathlib import Path


def geometry(strips, cells):
    from math import sin, cos
    h = 0.007
    lines = ["Title: facing dielectric strips for thin-gap quadrature"]
    for row in range(strips):
        # Staggered grids and unequal longitudinal spacing avoid artificial reuse
        # of identical panel geometries. All coordinates are in metres.
        x0 = 0.17 * h * sin(1.3 * row)
        base = row * 0.022 * h
        top = base + (0.008 + 0.0005 * sin(row + 0.7)) * h
        vertices = []
        for side, y in enumerate((top, base)):
            xs = [x0]
            for j in range(1, cells):
                displacement = 0.08 * sin(1.21 * j + row + 0.5 * side) + 0.04 * cos(0.43 * j + 0.71 * row)
                xs.append(x0 + h * (j + displacement))
            xs.append(x0 + h * cells)
            order = xs if side == 0 else reversed(xs)
            vertices.extend((x, y) for x in order)
        lines += [f"Segment: ribbon{row} 3", "properties: 3 1 0 1 0"]
        for start, end in zip(vertices, vertices[1:] + vertices[:1]):
            lines.append(" ".join(format(value, ".17g") for value in (*start, *end)))
    lines += ["IBCS_Resistances:", "", "Dielectrics:", "1 3.1 -0.18 1 0"]
    return "\n".join(lines) + "\n"


def run(args):
    t0 = time.perf_counter()
    sys.path.insert(0, str(Path(args.root).resolve() / "tools/GHOST"))
    import numpy as np
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.twod.assembly import thin_gap
    from ghost_backend.twod.assembly.native import near

    totals = {"calls": 0, "pairs": 0}
    if args.instrument:
        from threading import Lock
        lock = Lock()
        original = thin_gap.thin_gap_moments
        unique = set()
        requests = []

        def counted(obs, src, *params, **options):
            with lock:
                totals["calls"] += 1
                totals["pairs"] += len(obs[0])
                wavenumber = complex(params[0] if params else options["k"])
                derivative = bool(params[1] if len(params) > 1 else options["obs_normal_deriv"])
                requests.append(dict(pairs=len(obs[0]), k=[wavenumber.real, wavenumber.imag],
                                     obs_normal_deriv=derivative))
                for a, b, c, d in zip(obs[0], obs[1], src[0], src[1]):
                    first = tuple(sorted((tuple(a), tuple(b))))
                    second = tuple(sorted((tuple(c), tuple(d))))
                    unique.add(tuple(sorted((first, second))))
            return original(obs, src, *params, **options)

        thin_gap.thin_gap_moments = counted

    data = geometry(args.strips, args.cells)
    snap = build_geometry_snapshot(*parse_geometry(data))
    out = Path(args.out)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.with_suffix(".geo").write_text(data)
    angles = np.arange(0, 360, 2, dtype=float)
    options = dict(assembly_threads=args.threads, blas_threads=args.threads,
                   mesh_strategy="global", mesh_grading=False, basis_order=args.order,
                   factorization="dense")
    record = dict(strips=args.strips, cells=args.cells, ghz=args.ghz, basis_order=args.order,
                  angles=len(angles), threads=args.threads, native_near=near.available(),
                  instrumented=args.instrument, python=sys.version.split()[0])
    try:
        with cpu_allocation_scope(args.threads):
            result = solve_monostatic_rcs_2d(
                snap, [args.ghz], angles.tolist(), geometry_units="meters",
                strict_quality_gate=True, execution_options=options)
        fields = {}
        for source, channel in (("VV", "TE"), ("HH", "TM")):
            fields[channel] = np.array([complex(s["rcs_amp_real"], s["rcs_amp_imag"])
                                        for s in result["co_solved_samples"][source]])
            if len(fields[channel]) != len(angles) or not np.all(np.isfinite(fields[channel])):
                raise ValueError(f"Unexpected output for {channel}")
        np.savez(out.with_suffix(".npz"), angles=angles, **fields)
        meta = result["metadata"]
        record.update(ok=True, panels=meta.get("panel_count"), unknowns=meta.get("dense_largest_system"),
                      residual=meta.get("residual_norm_max"), degree=meta.get("polynomial_degree"),
                      backend=meta.get("linear_backend"), field_peak={p: float(np.max(np.abs(f))) for p,f in fields.items()})
    except Exception as ex:
        import traceback
        record.update(ok=False, refusal=repr(ex), traceback=traceback.format_exc())
    if args.instrument:
        record.update(totals, unordered_geometric_pairs=len(unique), requested_batches=requests)
    record["inside_seconds"] = time.perf_counter() - t0
    out.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record))
    return 0 if record["ok"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--strips", type=int, default=5)
    parser.add_argument("--cells", type=int, default=20)
    parser.add_argument("--order", type=int, default=1)
    parser.add_argument("--ghz", type=float, default=2.)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--instrument", action="store_true")
    sys.exit(run(parser.parse_args()))
