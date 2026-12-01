"""Compare independent solves at every frequency with guarded field interpolation."""
import argparse
from pathlib import Path
import json
import resource
import sys
import time

from_start = time.perf_counter()
initial_cpu = time.process_time()
import numpy as np

HERE = Path(__file__).resolve().parent
FIT = np.array([0, 2, 4, 6, 8])
CHECK = np.array([1, 7])


def interpolate(indices, nodes, fields):
    # Barycentric Lagrange form for five equally spaced nodes. No curve fitting.
    weights = np.array([1., -4., 6., -4., 1.])
    result = []
    for index in indices:
        match = np.flatnonzero(nodes == index)
        if match.size:
            result.append(fields[match[0]])
        else:
            w = weights / (index - nodes)
            result.append(np.einsum('i,ipa->pa', w / np.sum(w), fields))
    return np.stack(result)


def differences(actual, reference):
    peak = np.max(np.abs(reference), axis=-1)
    return np.max(np.abs(actual - reference), axis=-1) / np.maximum(peak, 1e-300)


def job(args):
    fixture = HERE / "fixtures" / (args.geometry + ".geo")
    freqs = np.linspace(args.lo, args.hi, 65)
    angles = np.arange(0., 360., 2.)
    observed = {}
    samples = np.zeros((len(freqs), 2, len(angles)), dtype=complex)
    intervals = []
    reference = None
    if args.replay:
        with np.load(args.replay) as data:
            reference = data["fields"]
            np.testing.assert_array_equal(data["frequency"], freqs)
    else:
        sys.path.insert(0, str(args.tree.resolve() / "tools/GHOST"))
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.execution.options import cpu_allocation_scope
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d
        geometry = build_geometry_snapshot(*parse_geometry(fixture.read_text()))

    def acquire(indices):
        pending = sorted(set(map(int, indices)) - observed.keys())
        if not pending:
            return
        if reference is not None:
            for i in pending:
                observed[i] = reference[i]
            return
        with cpu_allocation_scope(1):
            solved = solve_monostatic_rcs_2d(geometry, freqs[pending].tolist(), angles.tolist(),
                geometry_units="meters", material_base_dir=str(fixture.parent), strict_quality_gate=True,
                execution_options=dict(factorization="dense", mesh_grading=False, basis_order=1, assembly_threads=1, blas_threads=1))
        for j,i in enumerate(pending):
            observed[i] = np.empty((2,len(angles)),dtype=complex)
            for p,label in enumerate(("VV","HH")):
                rows = solved["co_solved_samples"][label][j*len(angles):(j+1)*len(angles)]
                if len(rows) != len(angles) or any(abs(float(x["frequency_ghz"])-freqs[i])>1e-11 for x in rows):
                    raise ValueError("Unexpected frequency in returned fields")
                observed[i][p] = [complex(x["rcs_amp_real"],x["rcs_amp_imag"]) for x in rows]

    def visit(start, stop):
        indices = np.arange(start, stop+1)
        if stop-start < 8:
            acquire(indices)
            return
        step = (stop-start)//8
        nodes = start + FIT*step
        checks = start + CHECK*step
        acquire(np.r_[nodes,checks])
        node_fields = np.stack([observed[i] for i in nodes])
        check_fields = np.stack([observed[i] for i in checks])
        error = float(np.max(differences(interpolate(checks,nodes,node_fields),check_fields)))
        accepted = bool(error <= args.target/4)
        intervals.append(dict(start=start,stop=stop,check_error=error,accepted=accepted))
        if accepted:
            samples[indices] = interpolate(indices,nodes,node_fields)
        else:
            mid = (start+stop)//2
            visit(start,mid)
            visit(mid,stop)

    if args.mode == "all":
        acquire(range(len(freqs)))
    else:
        visit(0,len(freqs)-1)
    for i,val in observed.items(): samples[i] = val
    assert np.isfinite(samples).all()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(args.out.with_suffix(".npz"),frequency=freqs,angles=angles,fields=samples,indices=np.array(sorted(observed)))
    stats=dict(geometry=args.geometry,lo=args.lo,hi=args.hi,target=args.target,mode=args.mode,
        replay=reference is not None,solved=len(observed),interpolated=len(freqs)-len(observed),
        intervals=intervals,cpu_s=time.process_time()-initial_cpu,wall_s=time.perf_counter()-from_start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
    args.out.with_suffix(".json").write_text(json.dumps(stats,indent=2)+"\n")
    print(args.out,stats["solved"],round(stats["wall_s"],2),round(stats["peak_mib"],1),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree",type=Path)
    parser.add_argument("geometry",choices=("notch","slot","tabulated"))
    parser.add_argument("lo",type=float)
    parser.add_argument("hi",type=float)
    parser.add_argument("mode",choices=("all","candidate"))
    parser.add_argument("out",type=Path)
    parser.add_argument("--target",type=float,default=1e-3)
    parser.add_argument("--replay",type=Path)
    job(parser.parse_args())
