"""Check Claude's outgoing sources, angular phase and amplitude without fitting an overall constant."""
import json
import sys
import os
from pathlib import Path
import numpy as np
from study_paths import OUT
import trefftz

sys.path.insert(0, str(Path(os.environ["GRIM_ROOT"]) / "tools/GHOST"))
from ghost_backend.validation.cylinder import C0, pec_cylinder_backscatter_amplitude

def vectors(deg):
    rad = np.deg2rad(deg)
    return np.c_[np.cos(rad),np.sin(rad)]

r = 0.017
offset = np.array([0.011,-0.0064])
src = [(offset + 0.72*r*x,0) for x in vectors(np.arange(90)*4.0)]
directions = vectors(np.arange(180)*2.)
fit = vectors((np.arange(240)+0.23)*1.5)
chk = vectors((np.arange(511)+0.41)*360/511)
angles=np.arange(180)*2.
stats, fields = [], {}
for ghz in [2.,9.,15.]:
    k = 2*np.pi*ghz*1e9/C0
    fit_points = offset + r*fit
    hold_points = offset + r*chk
    vf,gf = trefftz.basis(src,fit_points,fit,k)
    vh,gh = trefftz.basis(src,hold_points,chk,k)
    radiation = trefftz.far(src,k,angles)
    for pol,fit_matrix,hold_matrix in [("TM",vf,vh),("TE",gf,gh)]:
        def boundary_rhs(x,normal):
            rhs = -np.exp(1j*k*x@directions.T)
            return rhs if pol=="TM" else 1j*k*(normal@directions.T)*rhs
        coeff, *_ = np.linalg.lstsq(fit_matrix,boundary_rhs(fit_points,fit),rcond=1e-13)
        held=boundary_rhs(hold_points,chk)
        resid=np.max(np.abs(hold_matrix@coeff-held)) / np.max(abs(held))
        observed=-4j*np.einsum("ij,ji->i",radiation,coeff)
        exact=pec_cylinder_backscatter_amplitude(r,ghz*1e9,pol)*np.exp(2j*k*directions@offset)
        fields[f"f{ghz:g}{pol}"]=observed
        fields[f"ref{ghz:g}{pol}"]=exact
        stats.append(dict(ghz=ghz,pol=pol,heldout_boundary_error=float(resid),
                          field_error=float(np.max(abs(observed-exact))/np.max(abs(exact)))))
(OUT / "normalization.json").write_text(json.dumps(stats,indent=2)+"\n")
np.savez_compressed(OUT / "normalization.npz",angles=angles,**fields)
print(stats)
