"""Test the sampled storage floor on a literal collection of homogeneous thin strips.

From the repository root, with the ordinary native Linux GHOST libraries present:
  PYTHONPATH=tools/GHOST OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python \
    audits/codex-2026-12-03/issue27-reproduction/real_geometry_counterexample.py cluster 20 /tmp/cluster.json

Use cluster64 in place of cluster for the 64-sheet fixture. All lengths are metres.
The comparison covers tile operator storage for TM, through the real native
thin-layer Galerkin oracle. Factorization and the end-to-end mesh controller
are outside this experiment. The proposed gate is a separate research patch. Run the cluster64 command again
with --actual-fallback against main and against an export with Claude's
decline-before-assembly.patch applied. This uses the real opt-in verified_cur
option to trigger the normal hierarchical-to-tile fallback with a 16-MiB cap.
That option excludes thin-layer sources from its alternative column proposal.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.compressed.memory import sample_operator
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.compressed.runtime import coordinates
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.assembly.native import far, near, table
from ghost_backend.twod.geometry import Panel, _build_linear_mesh


def strips(case):
    # Closely spaced disjoint sheets span four spatial groups. The four
    # isolated sheets on the right are short and weakly coupled.
    count = 32 if case == "cluster" else 64
    nodes = 1024 // count
    for i in range(count):
        yield np.column_stack((np.linspace(0, .4, nodes), np.full(nodes, .0004*i)))
    for i in range(4):
        origin = .9 + .45*i
        yield np.column_stack((np.linspace(origin, .902 + .45*i, 256), np.zeros(256)))


def mesh_for(case):
    panels = []
    for i, vertices in enumerate(strips(case)):
        for a, b in zip(vertices, vertices[1:]):
            e = b - a
            length = np.linalg.norm(e)
            t = e / length
            normal = np.array([-t[1], t[0]])
            panels.append(Panel(f"strip{i}", 1, 0, 0, 0, a, b, (a+b)/2, t, normal, length))
    return _build_linear_mesh(panels)


def run(case, k):
    mesh = mesh_for(case)

    def oracle():
        return NativeOracle(mesh, None, "TM", k, "thin", layer=(2.5, 1., .00005))

    src = oracle()
    xy = coordinates(mesh, src.n)
    width = min(512, src.maximum_tile)
    s = sample_operator(src, xy, width)
    low = 2*s["operator_bytes"] - s["operator_allowance_bytes"]
    op = StreamedOperator(oracle(), xy, tile=width, budget=500*2**20)
    fitted = None
    cap = None
    if op.bytes < low:
        first_mib = max(16, -(-op.bytes//2**20))*2**20
        cap = first_mib if 16*2**20 <= first_mib < low else (op.bytes + low)//2
        fitted = StreamedOperator(oracle(), xy, tile=width, budget=cap).bytes
        assert op.bytes == fitted <= cap < low
    return dict(fixture=case, k_m_inv=k, panels=len(mesh.elements), n=src.n, tile=width,
                shipping_tile=src.maximum_tile, groups=len(op.groups), total_tiles=len(op.tiles),
                native=all(x() is not None for x in (far.library,near._dll,table.library)),
                sampled=s["samples"], bands=s["bands"], expected=s["operator_bytes"],
                allowance=s["operator_allowance_bytes"], reflected_low=low,
                full_operator_bytes=op.bytes, comparison_cap=cap, built_at_cap_bytes=fitted)


def actual_fallback(case, k):
    from ghost_backend.compressed.runtime import native
    mesh = mesh_for(case)
    result = dict(fixture=case, k_m_inv=k, panels=len(mesh.elements),
                  n=len(mesh.nodes), cap=16*2**20, far_method="verified_cur")
    try:
        op, _ = native(mesh, [], "TM", k, "thin", layer=(2.5, 1., .00005))
    except MemoryError as error:
        result.update(outcome="refused", message=str(error))
        return result
    plan = op.evidence["fallback_admission"]["forecasts"][0]
    result.update(outcome="assembled", full_operator_bytes=op.bytes,
                  reason=op.evidence["hmatrix_fallback"], expected=plan["operator_bytes"],
                  allowance=plan["operator_allowance_bytes"], cap=plan["storage_limit_bytes"],
                  groups=len(op.groups), tiles=len(op.tiles))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("fixture", choices=("cluster", "cluster64"))
    cli.add_argument("k", type=float)
    cli.add_argument("output", type=Path)
    cli.add_argument("--actual-fallback", action="store_true")
    args = cli.parse_args()
    start = time.monotonic()
    settings = dict(factorization="compressed", assembly_threads=1, blas_threads=1)
    if args.actual_fallback:
        settings.update(compressed_storage_mib=16, compressed_far_method="verified_cur")
    with execution_scope(settings, limit_blas=True):
        result = (actual_fallback if args.actual_fallback else run)(args.fixture, args.k)
    result["wall_s"] = time.monotonic()-start
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result),flush=True)
