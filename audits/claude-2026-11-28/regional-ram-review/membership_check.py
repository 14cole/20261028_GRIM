"""Are regional row memberships correct, and can one request change another's?

  GRIM_ROOT=<tree> python membership_check.py <label> <out.json>

Captures the real layouts of the rod-farm fixture (both polarizations) from a short solve, then:
  1. recomputes every request's memberships with the algorithm of main at 38ce928 (copied below) and compares;
  2. tries to modify each shared membership in place;
  3. modifies one request's membership by rebinding and by mutating weighted sets, and checks every other
     request, a second plan of the same layout, and the layout itself;
  4. sends a plan through pickle, as a spawned worker would receive it, modifies the copy, checks the original.
"""
import copy, json, os, pickle, sys
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.twod.formulations.regions as regions

EPS = regions.EPS
NAMES = ("rows", "s_rows", "k_rows")


def reference_plan(layout):
    """operator_plan of main at 38ce928, memberships only."""
    ifaces, props, region_ifaces = layout["ifaces"], layout["region_props"], layout["region_ifaces"]
    by_k = {}
    for rid, mis in region_ifaces.items():
        slot = by_k.setdefault(props[rid]["k"], {})
        rows = {n for mi in mis for n in ifaces[mi]["nodes"]}
        for mi in mis:
            request = slot.setdefault(("plain", mi), dict(rows=set(), s_rows=set(), k_rows=set()))
            request["rows"].update(rows)
            for observer in mis:
                target = ifaces[observer]
                if target["r_m"] >= 0 and target["r_p"] >= 0:
                    request["s_rows"].update(target["nodes"]); request["k_rows"].update(target["nodes"])
                else:
                    pec = np.abs(target["robin_alpha"]) <= EPS if layout["polarization"] == "TM" else np.zeros(target["n"], bool)
                    request["s_rows"].update(n for n, keep in zip(target["nodes"], pec) if keep)
                    request["k_rows"].update(n for n, keep in zip(target["nodes"], pec) if not keep)
    for mi, ifc in enumerate(ifaces):
        if not (ifc["pec_minus"] or ifc["pec_plus"]) or not np.any(np.abs(ifc["robin_alpha_elements"]) > EPS):
            continue
        rid = ifc["r_p"] if ifc["pec_minus"] else ifc["r_m"]
        slot = by_k.setdefault(props[rid]["k"], {})
        for mj in region_ifaces[rid]:
            slot["weighted", mj, mi] = dict(rows=set(ifc["nodes"]), s_rows=set(ifc["nodes"]), k_rows=set())
    return {(complex(k), key): value for k, slot in by_k.items() for key, value in slot.items()}


def keyed(plan):
    return {(complex(k), (r["kind"], r["source"]) if r["kind"] == "plain" else (r["kind"], r["source"], r["observer"])): r
            for k, group in plan for r in group}


def content(plan):
    return {key: tuple(frozenset(r[n]) for n in NAMES) for key, r in keyed(plan).items()}


layouts = {}
real = regions.operator_plan
def capture(layout):
    layouts.setdefault(layout["polarization"], layout)
    return real(layout)
regions.operator_plan = capture
parsed = parse_geometry(fixture.text(3))
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
with cpu_allocation_scope(1):
    solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], [0.0, 77.0, 140.0, 201.0, 333.0], geometry_units="meters",
        strict_quality_gate=True, execution_options=dict(factorization="dense", assembly_threads=1, blas_threads=1,
                                                         mesh_strategy="global", basis_order=1))
regions.operator_plan = real

report = dict(tree=sys.argv[1], polarizations={})
for pol, layout in sorted(layouts.items()):
    nodes_before = [list(i["nodes"]) for i in layout["ifaces"]]
    plan = real(layout)
    requests = keyed(plan)
    ref = reference_plan(layout)
    out = dict(requests=len(requests), plain=sum(k[1][0] == "plain" for k in requests), weighted=sum(k[1][0] == "weighted" for k in requests),
               wavenumber_groups=len(plan), regions=len(layout["region_ifaces"]),
               regions_sharing_a_wavenumber=len(layout["region_ifaces"]) - len(plan),
               interfaces_between_equal_wavenumbers=sum(1 for i in layout["ifaces"] if i["r_m"] >= 0 and i["r_p"] >= 0
                   and layout["region_props"][i["r_m"]]["k"] == layout["region_props"][i["r_p"]]["k"]),
               mixed_pec_impedance_interfaces=sum(1 for i in layout["ifaces"] if (i["pec_minus"] or i["pec_plus"])
                   and np.any(np.abs(i["robin_alpha_elements"]) > EPS) and np.any(np.abs(i["robin_alpha_elements"]) <= EPS)))
    out["same_keys_as_reference"] = set(requests) == set(ref)
    out["memberships_equal_reference"] = all(set(requests[k][n]) == ref[k][n] for k in ref for n in NAMES) if out["same_keys_as_reference"] else False
    sets = [(k, n, requests[k][n]) for k in requests for n in NAMES]
    owners = {}
    for k, n, s in sets:
        owners.setdefault(id(s), []).append((k, n))
    shared = {i: o for i, o in owners.items() if len(o) > 1}
    out.update(membership_slots=len(sets), distinct_objects=len(owners), objects_with_several_owners=len(shared),
               shared_objects_mutable=sum(not isinstance(next(s for k, n, s in sets if id(s) == i), frozenset) for i in shared))
    # 2. in-place modification of anything shared
    blocked = 0
    for i in shared:
        s = next(s for k, n, s in sets if id(s) == i)
        try:
            s.add(-1); s.discard(-1)
        except AttributeError:
            blocked += 1
    out["in_place_changes_refused_on_shared"] = f"{blocked} of {len(shared)}"
    # 3. change one request; look at everything else
    before = content(plan)
    victim = next(iter(requests))
    try:
        requests[victim]["rows"].add(-7)
    except AttributeError:
        requests[victim]["rows"] = requests[victim]["rows"] | {-7}
    for k in requests:
        if k[1][0] == "weighted":
            requests[k]["rows"].add(-9); requests[k]["s_rows"].add(-9)
            victim_w = k
            break
    else:
        victim_w = None
    after = content(plan)
    out["other_requests_changed"] = sorted(str(k) for k in before if k not in (victim, victim_w) and before[k] != after[k])
    out["fresh_plan_unchanged"] = content(real(layout)) == before
    out["layout_nodes_unchanged"] = [list(i["nodes"]) for i in layout["ifaces"]] == nodes_before
    # 4. a worker's copy
    original = real(layout); snapshot = content(original)
    clone = pickle.loads(pickle.dumps(original))
    out["pickled_copy_equal"] = content(clone) == snapshot
    for _, group in clone:
        for r in group:
            for n in NAMES:
                r[n] = set(r[n]) | {-3}
    out["original_unchanged_after_copy_modified"] = content(original) == snapshot
    report["polarizations"][pol] = out
    print(pol, json.dumps(out))
json.dump(report, open(sys.argv[2], "w"), indent=1)
