"""Normal shipping GUI Automatic/Standard invocation with progress and cancellation callbacks."""
import json
import os
from pathlib import Path
import threading
import tempfile
import time
import numpy as np
from ghost_backend.execution.options import automatic_run,execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.runs.setup import DEFAULT_QUALITY, check_run_setup, two_d_request
from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
from ghost_backend.execution.recovery import RecoveryRun

def main():
    out=Path(os.environ["GHOST_PANEL_PROBE"])
    # Clockwise, asymmetric convex conductor. Negative n requests panels per wavelength.
    pts=[(-.038,-.011),(-.028,.022),(.011,.031),(.042,.009),(.031,-.024),(-.012,-.034)]
    lines=["Title: GUI-equivalent Automatic panel telemetry","Segment: unbalanced hexagon 2","properties: 2 -24 0 0 0"]
    if os.environ.get("GUI_PANEL_FIXTURE")=="faceted":
        theta=-2*np.pi*np.arange(144)/144
        radius=.038*(1+.13*np.cos(3*theta-.5)+.1*np.sin(2*theta+.8))
        pts=list(zip(.012+radius*np.cos(theta),-.007+.71*radius*np.sin(theta)))
        lines=["Title: GUI-equivalent faceted magnetic dielectric","Segment: distorted cylinder 3","properties: 3 -24 0 1 0"]
    lines+=[" ".join(f"{x:g}" for x in (*a,*b)) for a,b in zip(pts,pts[1:]+pts[:1])]
    text="\n".join(lines+["IBCS_Resistances:","","Dielectrics:",("1 2.6 -0.12 1.12 -0.02" if os.environ.get("GUI_PANEL_FIXTURE")=="faceted" else ""),""])
    (out/"fixture.geo").write_text(text)
    snapshot=build_geometry_snapshot(*parse_geometry(text))
    profile=automatic_run("monostatic")
    angles=list(np.arange(-90.,90.))
    g=[2.,2.6,3.2,3.8]
    args=dict(max_panels=100000,solver_method=profile["solver_method"],geometry_snapshot=snapshot,
              frequencies_ghz=g,elevations_deg=angles,geometry_units="meters",material_base_dir=None,
              progress_callback=lambda *args: None,quality_thresholds=DEFAULT_QUALITY,
              abort_event=threading.Event(),mesh_convergence_policy=accuracy_target_policy("standard"))
    options=profile["execution_options"];prec=profile["lu_precision"]
    begin=time.perf_counter()
    rec=dict(pid=os.getpid(),frequencies=g,angles=len(angles),profile=profile,quality=DEFAULT_QUALITY)
    with tempfile.TemporaryDirectory(prefix="ghost-gui-control-") as recovery_root, execution_scope(options,limit_blas=True), preparation_scope(), sweep_mesh_scope(g), linear_precision(prec), compact_samples():
        try:
            recovery=None
            if os.environ.get("GUI_WORKER_ENTRY"):
                recovery=RecoveryRun.create(recovery_root,args,options,prec,True,solver_kind="2d",source_path=str(out/"fixture.geo"))
                args=recovery.arguments(args)
                req=two_d_request(g,angles,"meters",True,"standard","monostatic",[])
                check_run_setup(args["geometry_snapshot"],args["material_base_dir"],req,lambda:None,output_frequency_count=1)
            rec["preflight_and_recovery"]=recovery is not None
            r=run_fresh(solve_monostatic_rcs_2d_certified,args,options,prec,True,frequency_workers="auto",recovery=recovery)
            m=r["metadata"]
            for k in ("mesh_convergence_certified","panel_count","quality_gate","runtime_profile","frequency_workers"):
                if k in m: rec[k]=m[k]
            def fld(rows):
                return np.array([complex(v["rcs_amp_real"],v["rcs_amp_imag"]) for v in rows])
            np.savez(out/"fields.npz",angles=angles,GHz=g,**{k:fld(rows) for k,rows in r["co_solved_samples"].items()})
            rec["published"]=True
        except Exception as exc:
            rec["error"]=str(exc)
            raise
        finally:
            rec["seconds"]=time.perf_counter()-begin
            (out/"job.json").write_text(json.dumps(rec,default=str,indent=2)+"\n")
if __name__=="__main__": main()
