"""Add independent Green-identity equations to the research Nyström matrix at off-boundary probes."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from numpy.polynomial.legendre import leggauss,legvander
from scipy import linalg,special
from scipy.stats import qmc

study=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(study/"nystrom"))
sys.path.insert(0,str(study/"resonance"))
import coated
from scan import outer,core,angles,mode_frequency


def inside_distance(x,v):
    """Return winding parity and shortest Euclidean distance to every literal boundary edge."""
    a=v
    e=np.roll(v,-1,axis=0)-v
    y=x[:,None,:]-a
    t=np.clip(np.einsum("pnd,nd->pn",y,e)/np.sum(e*e,axis=1),0,1)
    distance=np.linalg.norm(y-t[:,:,None]*e,axis=2).min(axis=1)
    within=np.zeros(len(x),bool)
    for i,edge in enumerate(e):
        if edge[1]!=0:
            a0=a[i]
            within ^= ((a0[1]>x[:,1])!=((a0[1]+edge[1])>x[:,1])) & (x[:,0]<a0[0]+(x[:,1]-a0[1])*edge[0]/edge[1])
    return within,distance


def points(vout,vin,seed,counts):
    lo=vout.min(axis=0); hi=vout.max(axis=0); span=hi-lo
    x=lo-.32*span+1.64*span*qmc.Halton(2,scramble=True,seed=seed).random(512)
    ino,do=inside_distance(x,vout)
    inc,dc=inside_distance(x,vin)
    safe=(do>.025*min(span)) & (dc>.025*min(span))
    result={}
    for group,mask,number in zip(("core","annulus","outside"),(ino&inc,ino&~inc,~ino&~inc),counts):
        result[group]=x[safe&mask][:number]
        if len(result[group])!=number: raise ValueError("Insufficient points at the chosen distance.")
    return result


def potentials(mesh,k,x,order):
    """Independent quadrature of each panel interpolant at nonsingular targets."""
    q,w=leggauss(order)
    basis=legvander(q,mesh.order-1)@np.linalg.inv(legvander(2*mesh.t-1,mesh.order-1))
    delta=mesh.ends-mesh.starts
    z=mesh.starts[:,None,:]+.5*(q+1)[None,:,None]*delta[:,None,:]
    d=x[:,None,None,:]-z
    r=np.linalg.norm(d,axis=3)
    normal=np.einsum("gpqd,pd->gpq",d,mesh.panel_normal)/r
    weights=mesh.lengths[:,None]*w[None,:]/2
    slp=-.25j*special.hankel2(0,k*r)*weights
    dlp=-.25j*k*special.hankel2(1,k*r)*normal*weights
    return tuple((v@basis).reshape(len(x),-1) for v in (slp,dlp))


def constraints(o,c,k,k1,beta,pol,x,d,order,selector):
    n,m=len(o.z),len(c.z)
    p=np.vstack([x["core"],x["annulus"]])
    s,t=potentials(o,k,p,order)
    air=np.column_stack([-t,k*s,np.zeros((len(p),m))])
    targets=np.exp(1j*k*p@d)
    p=np.vstack([x["core"],x["outside"]])
    so,do=potentials(o,k1,p,order)
    sc,dc=potentials(c,k1,p,order)
    shell=np.column_stack([-do,beta*k*so,dc if pol=="TE" else -k*sc])
    empty=np.zeros((len(shell),d.shape[1]),complex)
    if selector=="air_only":return air,targets
    if selector=="shell_outside_only":return shell[len(x["core"]):],empty[len(x["core"]):]
    if selector=="both_without_core":return np.vstack([air[len(x["core"]):],shell[len(x["core"]):]]),np.vstack([targets[len(x["core"]):],empty[len(x["core"]):]])
    return np.vstack([air,shell]),np.vstack([targets,empty])


def run(material,mode,ratio,depth,options,out,store,*,circle_sides=0,fine_reference=False):
    eps={"vacuum":1.,"lossless":2.25,"lossy":2.25-.0225j}[material]
    freq=mode_frequency(mode,eps)*ratio
    k=2*np.pi*freq*1e9/coated.C0; k1=k*np.sqrt(eps)
    p=5
    o=coated.make_mesh(outer,p,depth)
    if circle_sides:
        theta=2*np.pi*np.arange(circle_sides)/circle_sides
        core_outline=np.array([-.004,.002])+.025*np.column_stack([np.cos(theta),np.sin(theta)])
        c=coated.make_mesh(core_outline,4,0)
    else:
        core_outline=core
        c=coated.make_mesh(core_outline,p,depth)
    n=len(o.z)
    direction=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    inc=np.exp(1j*k*o.z@direction)
    t0=perf_counter()
    blocks,_=coated._operators(o,c,k,k1,32,False)
    assembly=perf_counter()-t0
    hb,hx=coated._operators(o,c,k,k1,40,True)
    hold=points(outer,core_outline,119,(17,13,11))
    guarded=points(outer,core_outline,47,(8,6,5))
    refsub=64 if material=="vacuum" else 24
    if fine_reference: refsub=96 if material=="vacuum" else 48
    refpath=study/"resonance"/"results"/f"ghost_{mode}_e{material}_r{ratio:g}_s{refsub}_p2.npz"
    if circle_sides:
        refpath=study/"resonance"/"results"/f"circle_n{circle_sides}_outer_r{ratio:g}_d{depth}.npz"
    with np.load(refpath) as archive:
        assert np.array_equal(angles,archive["angle" if circle_sides else "angles_deg"])
        refs={pol:archive[("exact_" if circle_sides else "")+pol].copy() for pol in ("TE","TM")}
    for pol,beta in (("TE",eps),("TM",1.)):
        A=coated._system(blocks,pol,beta); HA=coated._system(hb,pol,beta)
        B=np.zeros((len(A),len(angles)),complex); B[:n]=inc
        H=np.zeros_like(B); H[:n]=np.exp(1j*k*hx@direction)
        HP,HR=constraints(o,c,k,k1,beta,pol,hold,direction,41,"all")
        for config,weight in options:
            start=perf_counter()
            if config=="standard":
                E=A; F=B; build=0.
                x=linalg.lu_solve(linalg.lu_factor(A,check_finite=False),B,check_finite=False)
                cols=np.linalg.norm(E,axis=0)
            else:
                C,G=constraints(o,c,k,k1,beta,pol,guarded,direction,27,config)
                E=np.vstack([A,weight*C]); F=np.vstack([B,weight*G])
                cols=np.linalg.norm(E,axis=0)
                build=perf_counter()-start
                x=linalg.lstsq(E/cols,F,cond=None,lapack_driver="gelsy",check_finite=False)[0]/cols[:,None]
            elapsed=perf_counter()-start
            sv=linalg.svdvals(E/cols,check_finite=False)
            r=A@x-B; rhold=HA@x-H; rprobe=HP@x-HR; raug=(E@x-F)
            u=x[:n]; q=k*x[n:2*n]
            bare=np.sum(o.weights[:,None]*inc*(q-1j*k*(o.normal@direction)*u),axis=0)
            ref=refs[pol]
            key=f"{material}_{mode}_{ratio:g}_d{depth}_{pol}_{config}_{weight:g}"
            alt_key=study/"resonance"/"results"/f"{mode}_e{material}_r{ratio:g}_d{depth}_p5.npz"
            if circle_sides: alt_key=refpath
            if config=="standard" and alt_key.is_file():
                with np.load(alt_key) as published:
                    duplicate=float(np.max(abs(bare-published[pol]))/np.max(abs(ref)))
            else:duplicate=None
            store[key]=bare
            meta=dict(material=material,mode=mode,ratio=ratio,frequency_ghz=float(freq),depth=depth,pol=pol,
                      route=config,weight=weight,rows=len(E),unknowns=len(A),reference_file=refpath.name,
                      condition_2_after_column_norm=float(sv[0]/sv[-1]),relative_min_singular=float(sv[-1]/sv[0]),
                      full_relative_residual=float(np.max(np.linalg.norm(r,axis=0)/np.linalg.norm(B,axis=0))),
                      augmented_relative_residual=float(np.max(np.linalg.norm(raug,axis=0)/np.linalg.norm(F,axis=0))),
                      heldout_collocation_peak=float(np.max(abs(rhold))),heldout_air_green_peak=float(np.max(abs(rprobe[:30]))),
                      heldout_shell_green_peak=float(np.max(abs(rprobe[30:]))),
                      field_rel_peak=float(np.max(abs(bare-ref))/np.max(abs(ref))),
                      core_trace_rms_peak=float(np.max(np.sqrt(np.average(abs(x[2*n:])**2,axis=0,weights=c.weights)))),
                      duplicate_vs_published_standard=duplicate,trace_assembly_s=assembly,augmented_row_build_s=build,
                      setup_and_solve_s=elapsed,extra_matrix_bytes=int((len(E)-len(A))*len(A)*np.dtype(complex).itemsize))
            with (out/"rows.jsonl").open("a") as h:h.write(json.dumps(meta)+"\n")
            print(key,*(f"{meta[s]:.3g}" for s in ("condition_2_after_column_norm","field_rel_peak","heldout_shell_green_peak","full_relative_residual")),flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    ap.add_argument("--extra",action="store_true")
    args=ap.parse_args();args.out.mkdir(exist_ok=False)
    store={"angles_deg":angles}
    if args.extra:
        options=[("standard",1.),("all",1.)]
        for mat in ("vacuum","lossless"):
            for ratio in (.9999,1.,1.0001):
                run(mat,"core",ratio,4,options,args.out,store,fine_reference=True)
        for ratio in (1.,.98,1.02):
            run("vacuum","outer",ratio,4,options,args.out,store,circle_sides=96)
        np.savez_compressed(args.out/"fields.npz",**store)
        return
    for mat,mode in (("vacuum","core"),("lossless","core"),("lossy","core"),("vacuum","outer")):
        for ratio in (1.,.98,1.02):
            options=[("standard",1.),("all",1.)]
            if mat=="vacuum" and mode=="core" and ratio==1:
                options += [("air_only",1.),("shell_outside_only",1.),("both_without_core",1.),("all",.1),("all",10.)]
            run(mat,mode,ratio,4,options,args.out,store)
            np.savez_compressed(args.out/"fields.npz",**store)
    for depth in (1,2,3):
        run("vacuum","core",1.,depth,[("standard",1.),("all",1.)],args.out,store)
    np.savez_compressed(args.out/"fields.npz",**store)


if __name__=="__main__":main()
