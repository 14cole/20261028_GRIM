"""Fresh fixed-final-mesh solve with stage-wise time and peak RSS for both channels."""
import argparse
import json
from pathlib import Path
import resource
import sys
from time import perf_counter
import numpy as np
from scipy import linalg

here=Path(__file__).resolve().parent
study=here.parent
sys.path.insert(0,str(study/"guard"))
from experiment import coated, constraints, points


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.


def guarded_solve(A,B,C,G):
    """Column-scaled pivoted QR, using the same Householder factors for all 180 directions."""
    E=np.vstack([A,C])
    F=np.asfortranarray(np.vstack([B,G]))
    scale=np.linalg.norm(E,axis=0)
    qr0=np.asfortranarray(E/scale)
    _,_,_,w,info=linalg.lapack.zgeqp3(qr0,lwork=-1)
    assert info==0
    qr,jpvt,tau,_,info=linalg.lapack.zgeqp3(qr0,lwork=int(w[0].real),overwrite_a=True)
    assert info==0
    rcond,info=linalg.lapack.ztrcon(qr[:len(scale),:],norm='1',uplo='U')
    assert info==0 and rcond>0
    _,w,info=linalg.lapack.zunmqr('L','C',qr,tau,F,lwork=-1)
    assert info==0
    transformed,_,info=linalg.lapack.zunmqr('L','C',qr,tau,F,lwork=int(w[0].real),overwrite_c=True)
    assert info==0
    permuted=linalg.solve_triangular(qr[:len(scale),:],transformed[:len(scale)],check_finite=False)
    x=np.empty_like(permuted)
    x[jpvt-1]=permuted
    return x/scale[:,None],float(1/rcond)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",choices=("asymmetric","near_gap"))
    p.add_argument("route",choices=("lu","guarded"))
    p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.mkdir(exist_ok=False,parents=True)
    times={}; peaks={}
    start=perf_counter()
    fixture=json.loads((study/"fixtures"/(a.fixture+".json")).read_text())
    schedule=json.loads((study/"adaptive"/"results"/(a.fixture+"_1e-3_r1")/"record.json").read_text())
    selected=schedule["levels"][-1]
    order,depth=selected["order"],selected["depth"]
    assert schedule["accepted"] and schedule["target"]==1e-3
    outer=np.asarray(fixture["outer_ccw"]); core=np.asarray(fixture["core_ccw"])
    eps=complex(*fixture["eps_r"]); mu=complex(*fixture["mu_r"])
    k=2*np.pi*fixture["frequency_ghz"]*1e9/coated.C0;k1=k*np.sqrt(eps*mu)
    angles=np.array(fixture["angles_deg"])
    dirs=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    o=coated.make_mesh(outer,order,depth);c=coated.make_mesh(core,order,depth)
    n=len(o.z)
    def mark(key):
        times[key]=perf_counter()-start
        peaks[key]=rss()
    blocks,_=coated._operators(o,c,k,k1,24,False)
    mark("after_common_assembly")
    seeds={}; points_ok=True
    try:
        if a.route=="guarded": seeds["update"]=points(outer,core,47,(8,6,5))
        seeds["validation"]=points(outer,core,119,(17,13,11))
    except ValueError as exc:
        (a.out/"record.json").write_text(json.dumps(dict(status="unavailable_points",reason=str(exc)))+"\n")
        return
    inc=np.exp(1j*k*o.z@dirs)
    B=np.zeros((2*n+len(c.z),len(angles)),complex);B[:n]=inc
    assert len(B)==selected["unknowns"]
    fields={"angles_deg":angles}
    currents={}
    metrics={}
    for pol,beta in (("TE",eps),("TM",mu)):
        A=coated._system(blocks,pol,beta)
        if a.route=="lu":
            lu,piv=linalg.lu_factor(A,check_finite=False)
            rcond,info=linalg.lapack.zgecon(lu,np.linalg.norm(A,1))
            assert info==0 and rcond>0
            x=linalg.lu_solve((lu,piv),B,check_finite=False)
            estimate=float(1/rcond)
            del lu,piv
        else:
            C,G=constraints(o,c,k,k1,beta,pol,seeds["update"],dirs,27,"all")
            x,estimate=guarded_solve(A,B,C,G)
            del C,G
        residual=np.linalg.norm(A@x-B,axis=0)/np.linalg.norm(B,axis=0)
        fields[pol]=np.sum(o.weights[:,None]*inc*(k*x[n:2*n]-1j*k*(o.normal@dirs)*x[:n]),axis=0)
        metrics[pol]=dict(original_residual_max=float(residual.max()),factor_condition_estimate=estimate)
        currents[pol]=x
        del A,x
    del blocks
    mark("after_both_solves_and_fields")
    for pol,beta in (("TE",eps),("TM",mu)):
        HP,HR=constraints(o,c,k,k1,beta,pol,seeds["validation"],dirs,41,"all")
        error=HP@currents[pol]-HR
        metrics[pol].update(heldout_air_identity_max=float(np.max(abs(error[:30]))),
                            heldout_shell_identity_max=float(np.max(abs(error[30:]))))
        del HP,HR,error
    mark("after_independent_physical_holdout")
    hblocks,hx=coated._operators(o,c,k,k1,40,True)
    incident=np.exp(1j*k*hx@dirs)
    for pol,beta in (("TE",eps),("TM",mu)):
        H=coated._system(hblocks,pol,beta)
        delta=H@currents[pol];delta[:n]-=incident
        metrics[pol]["heldout_collocation_max"]=float(np.max(abs(delta)))
        del H,delta
    del hblocks
    mark("after_shifted_boundary_holdout")
    np.savez_compressed(a.out/"fields.npz",**fields)
    mark("through_field_write")
    data=dict(scene=a.fixture,route=a.route,status="completed",angles=len(angles),order=order,depth=depth,unknowns=len(B),
              normalized_shell_contrast=[eps.real,eps.imag,mu.real,mu.imag],times_cumulative_s=times,
              process_peak_so_far_mib=peaks,threshold_clearance_m=float(.025*min(np.ptp(outer,axis=0))),
              probe_counts={key:{group:len(arr) for group,arr in val.items()} for key,val in seeds.items()},
              metrics=metrics)
    (a.out/"record.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":main()
