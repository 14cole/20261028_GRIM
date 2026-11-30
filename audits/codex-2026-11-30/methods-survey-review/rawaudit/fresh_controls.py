"""Fresh controls of the submitted solver, with separately computed errors and literal fields."""
import argparse
import json
import resource
from time import perf_counter

import numpy as np
from study_paths import AUDITS, OUT
import fx
import nystrom_pec
import trefftz

A = np.arange(0.0, 360.0, 2.0)
POL = ("TE", "TM")

def relative(a, b):
    return float(np.max(np.abs(a - b)) / np.max(np.abs(b)))

def control(case):
    zt = np.load(AUDITS / "controller-review/results/twin_fields.npz")
    if case == "cert":
        from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
        from ghost_backend.execution.options import cpu_allocation_scope
        from ghost_backend.twod.solver import solve_bistatic_rcs_2d
        inc, obs = np.arange(0., 360., 10.), np.arange(360.)
        fx.FIXTURES["twin"] = (4.4,) + fx.FIXTURES["twin"][1:]
        for density in [14, 20]:
            snap = build_geometry_snapshot(*parse_geometry(fx.text("twin",density=density)))
            with cpu_allocation_scope(1):
                r = solve_bistatic_rcs_2d(snap,[4.4],inc.tolist(),obs.tolist(),geometry_units="meters")
            fields, result = {}, {"ppw":density}
            for pol,label in zip(POL,("VV","HH")):
                field = np.array([complex(row["rcs_amp_real"],row["rcs_amp_imag"]) for row in
                                  r["co_solved_samples"][label]]).reshape(36,360)
                phase = field * .25j
                integral = np.sum(np.abs(phase)**2,axis=1) * (2*np.pi/len(obs))
                forward = phase[np.arange(len(inc)),((inc+180.)%360).astype(int)]
                square = field[:,::10]
                reference = zt["ref_4.4_"+pol]
                mono = field[np.arange(36),inc.astype(int)]
                error = float(np.max(abs(mono-reference[::5])) / np.max(abs(reference)))
                fields[pol] = field
                result[pol] = {"energy_defect_max":float(np.max(abs(integral+2*np.pi*forward.real)/integral)),
                               "reciprocity":relative(square,square.T),"error":error}
            np.savez_compressed(OUT / f"bistatic_twin{density}.npz",inc=inc,obs=obs,**fields)
            yield result
    elif case == "trefftz":
        for name,polys,ghz,nterm in [("notch",[fx.NOTCH],3.,30),("twin",[fx.TWIN_A,fx.TWIN_B],4.4,30)]:
            lam = trefftz.C0/ghz/1e9
            obj = trefftz.Conductor(polys,ghz,n_pole=nterm,n_multi=2,offsets=(lam/10,lam/5),per_wavelength=30)
            result,fields = {"case":name}, {}
            for pol in POL:
                f, fit, held = obj.solve(pol,A,corner_power=0.)
                fields[pol],fields[pol+"_heldout"] = -4j*f,held
                if name == "notch":
                    ref = np.load(AUDITS/"precision-review/results/ref/notch.npz")["ref_"+pol]
                else:
                    ref = zt["ref_4.4_"+pol]
                result[pol] = {"error":relative(fields[pol],ref),"heldout":float(held.max())}
            np.savez_compressed(OUT / f"trefftz_{name}30.npz",**fields)
            yield result
    elif case == "mode":
        cfg = fx.fixtures
        ghz = cfg.C0 / 2 * np.sqrt(1 / .10**2 + 1 / .06**2) / 1e9
        verts = cfg.rectangle(.1,.06,(0.,0.))
        fx.FIXTURES["rect"] = (ghz, [("rect",2,0,0,fx.loop(verts))], {}, 1.0)
        fields, result = {}, {"ghz":ghz}
        for div,depth in [(5,8),(8,12),(14,15)]:
            ref = fx.methods.ghost(fx.text("rect",layers=depth,fixed=fx.shortest_wavelength("rect")/div),
                                   ghz,A,threads=1,factorization="dense",basis_order=3)
            for pol in POL:
                fields[f"p3d{div}_{pol}"] = ref[pol]
        result["reference_spread"] = {p:relative(fields["p3d8_"+p],fields["p3d14_"+p]) for p in POL}
        b = nystrom_pec.Bodies([verts],ghz,8,10,0.5)
        for pol,methods in [("TE",("plain","chief")),("TM",("plain","cfie"))]:
            for form in methods:
                F,ext,t = b.solve(pol,A,form)
                fields[f"{form}_{pol}"] = F
                result[f"{form}_{pol}"] = {"error_fine":relative(F,fields["p3d14_"+pol]),
                                           "error_original":relative(F,fields["p3d8_"+pol]),
                                           "condition":b.cond,"max_interior":float(ext.max()),"solve_s":t}
        result["rectified_chief_condition"] = float(np.linalg.cond(np.vstack((.5*np.eye(len(b.z))-b.D,-b.Di))))
        rounded = np.nextafter(ghz, float("inf"))
        adjacent = nystrom_pec.Bodies([verts], rounded, 8, 10, 0.5)
        fields["plain_TE_plus1ulp"], _, _ = adjacent.solve("TE", A, "plain")
        result["plain_TE_plus1ulp"] = {"ghz":rounded, "error":relative(fields["plain_TE_plus1ulp"],fields["p3d14_TE"])}
        np.savez_compressed(OUT / "rect.npz",**fields)
        yield result

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case",choices=["mode","cert","trefftz"])
    case = parser.parse_args().case
    start=perf_counter()
    rows=list(control(case))
    stats={"cases":rows,"wall_after_imports_s":perf_counter()-start,
           "peak_RSS_MiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    (OUT / f"{case}.json").write_text(json.dumps(stats,indent=2)+"\n")
    print(case,json.dumps(stats,default=str,indent=1),flush=True)
