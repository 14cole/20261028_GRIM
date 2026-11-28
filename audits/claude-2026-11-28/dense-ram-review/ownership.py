"""Who owns the plane-wave loads?  Tests run inside a real monostatic batch of the bean fixture.

  GRIM_ROOT=<tree> python ownership.py <label> <out.json>

Reference for every projection: the same far-field routine with the load slot emptied, so it walks the geometry.
"""
import json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.twod.formulations.dielectric as dielectric
import ghost_backend.twod.assembly.kernels as kernels
from ghost_backend.twod.assembly.session import current_session

label, out_path = sys.argv[1:3]
report = dict(tree=label, has_readonly=False)
rng = np.random.default_rng(11)
seen = {}


def rel(a, b):
    return float(np.max(abs(np.asarray(a) - np.asarray(b))) / max(float(np.max(abs(np.asarray(b)))), 1e-300))


def reference(mesh, rho, k, angles, potential):
    cache = kernels._load_cache()
    saved = cache.pop("latest", None)
    try:
        return np.array(kernels.farfield(mesh, rho, k, angles, potential))
    finally:
        if saved is not None:
            cache["latest"] = saved


def attempt(action):
    try:
        action(); return "allowed"
    except Exception as exc:
        return "refused: " + type(exc).__name__


real = dielectric.rhs_many
def experiments(mesh, k0, angles, **kw):
    if seen:
        return real(mesh, k0, angles, **kw)
    seen["session"] = current_session()
    n = len(mesh.nodes); angles = np.asarray(angles, float)
    cache = kernels._load_cache()
    report.update(nodes=n, columns=len(angles), load_slot_active=cache is not None, degree=len(mesh.elements[0].node_ids) - 1,
                  solver_requested_readonly=bool(kw.get("readonly")))
    rho = rng.standard_normal((n, len(angles))) + 1j * rng.standard_normal((n, len(angles)))
    one = rho[:, :1].copy()

    # A. ordinary builder, then the caller overwrites its right-hand side.
    rhs = real(mesh, k0, angles)
    a = dict(writable=bool(rhs.flags.writeable))
    before = {p: np.array(kernels.farfield(mesh, rho, k0, angles, p)) for p in ("SLP", "DLP")}
    walk = {p: reference(mesh, rho, k0, angles, p) for p in ("SLP", "DLP")}
    rhs[:] = 0
    after = {p: np.array(kernels.farfield(mesh, rho, k0, angles, p)) for p in ("SLP", "DLP")}
    a.update(projection_unchanged_after_caller_zeroed_rhs={p: bool(np.array_equal(before[p], after[p])) for p in before},
             change_relative_to_reference={p: rel(after[p], walk[p]) for p in before},
             cached_vs_geometry_walk={p: rel(before[p], walk[p]) for p in before})
    report["ordinary_builder"] = a

    # F. weighted boundary: the derivative weights must stay the pure derivative.
    coefficients = rng.standard_normal(len(mesh.elements)) + 1j * rng.standard_normal(len(mesh.elements))
    kernels.incident_loads(mesh, k0, angles, observation_coefficients=coefficients)
    report["weighted_boundary"] = dict(dlp_vs_geometry_walk=rel(kernels.farfield(mesh, rho, k0, angles, "DLP"), walk["DLP"]),
                                       slp_vs_geometry_walk=rel(kernels.farfield(mesh, rho, k0, angles, "SLP"), walk["SLP"]))

    try:
        frozen = real(mesh, k0, angles, readonly=True)
    except TypeError:
        frozen = None
    if frozen is not None:
        report["has_readonly"] = True
        loads = kernels._load_cache()["latest"][2]
        b = dict(rhs_writable=bool(frozen.flags.writeable), shares_memory_with_rhs={k: bool(np.shares_memory(v, frozen)) for k, v in loads.items() if hasattr(v, "shape")},
                 writes={
                     "rhs[0,0]=1": attempt(lambda: frozen.__setitem__((0, 0), 1)),
                     "rhs[:n] *= 2": attempt(lambda: np.multiply(frozen[:n], 2, out=frozen[:n])),
                     "u view [0,0]=1": attempt(lambda: loads["u"].__setitem__((0, 0), 1)),
                     "dn view [0,0]=1": attempt(lambda: loads["dn"].__setitem__((0, 0), 1)),
                     "u view writeable=True": attempt(lambda: setattr(loads["u"].flags, "writeable", True)),
                     "np.add.at(dn view)": attempt(lambda: np.add.at(loads["dn"], [0], 1)),
                     "fresh view of rhs[n:] [0,0]=1": attempt(lambda: frozen[n:].__setitem__((0, 0), 1)),
                     "np.asarray(rhs)[0,0]=1": attempt(lambda: np.asarray(frozen).__setitem__((0, 0), 1)),
                 })
        shared = {p: np.array(kernels.farfield(mesh, rho, k0, angles, p)) for p in ("SLP", "DLP")}
        b.update(vs_geometry_walk={p: rel(shared[p], walk[p]) for p in shared},
                 vs_ordinary_builder_bitwise={p: bool(np.array_equal(shared[p], before[p])) for p in shared},
                 vs_ordinary_builder_relative={p: rel(shared[p], before[p]) for p in shared},
                 one_column={p: rel(kernels.farfield(mesh, one, k0, angles, p), reference(mesh, one, k0, angles, p)) for p in shared},
                 zero_density_all_zero={p: bool(np.all(np.array(kernels.farfield(mesh, np.zeros_like(rho), k0, angles, p)) == 0)) for p in shared},
                 rhs_equals_ordinary_rhs=bool(np.array_equal(frozen, real(mesh, k0, angles, readonly=False))))
        # restore the borrowed slot (the line above rebuilt an ordinary one)
        frozen = real(mesh, k0, angles, readonly=True)
        other_angles = angles[::-1] + 0.37
        b["stale_slot_not_used"] = dict(
            other_angles=rel(kernels.farfield(mesh, rho, k0, other_angles, "SLP"), reference(mesh, rho, k0, other_angles, "SLP")),
            other_wavenumber=rel(kernels.farfield(mesh, rho, 1.07 * k0, angles, "DLP"), reference(mesh, rho, 1.07 * k0, angles, "DLP")),
            masked_elements=rel(kernels.farfield(mesh, rho, k0, angles, "SLP", element_mask=np.arange(len(mesh.elements)) % 2 == 0),
                                reference_masked(mesh, rho, k0, angles)))
        # Last, deliberately: the array that owns the data can switch writing back on.
        owner = dict(owner_can_re_enable_writing=attempt(lambda: setattr(frozen.flags, "writeable", True)))
        if frozen.flags.writeable:
            keep = frozen[n:, 0].copy()
            frozen[n:, 0] *= 2
            owner["dlp_error_after_owner_wrote"] = rel(kernels.farfield(mesh, rho, k0, angles, "DLP"), walk["DLP"])
            frozen[n:, 0] = keep
        b["owner"] = owner
        report["borrowed_views"] = b
    return real(mesh, k0, angles, **kw)


def reference_masked(mesh, rho, k, angles):
    cache = kernels._load_cache(); saved = cache.pop("latest", None)
    try:
        return np.array(kernels.farfield(mesh, rho, k, angles, "SLP", element_mask=np.arange(len(mesh.elements)) % 2 == 0))
    finally:
        if saved is not None: cache["latest"] = saved


dielectric.rhs_many = experiments
parsed = parse_geometry(fixture.bean(384, 2))
snap = build_geometry_snapshot(*parsed)
degree = int(os.environ.get("BASIS", "1"))
with cpu_allocation_scope(1):
    result = solver.solve_monostatic_rcs_2d(snap, [4.0], np.arange(0.0, 360.0, 3.0).tolist(), geometry_units="meters",
        strict_quality_gate=True, execution_options=dict(factorization="dense", assembly_threads=1, blas_threads=1,
                                                         mesh_strategy="global", basis_order=degree))
session = seen.get("session")
report["after_solve"] = dict(solve_completed=True, load_slot_entries=None if session is None else sorted(k for k in session.plane_wave_loads))
json.dump(report, open(out_path, "w"), indent=1)
print(json.dumps(report, indent=1))
