"""Resolve an asymmetric 256-side input using its literal edges and normals in both methods."""
from pathlib import Path
from time import perf_counter
import argparse
import json
import sys
import numpy as np
from scipy import linalg
from transmission import C0, EPS, MU, DIRECTION, DEGREES, relative, boundary_system


def load_mesh(text):
    lines = text.splitlines()
    edges = np.array([list(map(float,line.split())) for line in lines[3:lines.index("ibcs:")]])
    assert np.allclose(edges[:,2:],np.roll(edges[:,:2],-1,axis=0),atol=1e-14,rtol=0)
    # GHOST input is clockwise. The trial uses the outward normal to a CCW contour.
    return edges[::-1,2:]


def samples(v, param):
    edges = np.roll(v,-1,axis=0)-v
    lengths=np.linalg.norm(edges,axis=1)
    arc=np.r_[0.,np.cumsum(lengths)]
    pos=param*arc[-1]
    index=np.searchsorted(arc,pos,side="right")-1
    frac=(pos-arc[index])/lengths[index]
    normals=np.column_stack([edges[:,1],-edges[:,0]])/lengths[:,None]
    return v[index]+frac[:,None]*edges[index],normals[index]


def reference(text, path, mult, solver, parse_geometry, build_geometry_snapshot, cpu_allocation_scope, export_solver_result):
    contents=text.replace("properties: 3 1 0 1 0",f"properties: 3 {mult} 0 1 0")
    assert mult==1 or contents!=text
    path.with_suffix(".geo").write_text(contents)
    snap=build_geometry_snapshot(*parse_geometry(contents))
    with cpu_allocation_scope(1):
        start=perf_counter()
        res=solver.solve_monostatic_rcs_2d(snap,[2.65],DEGREES.tolist(),geometry_units="meters",strict_quality_gate=True,
                                         compute_condition_number=True,execution_options=dict(mesh_strategy="global",basis_order=1,
                                         factorization="dense",assembly_threads=1,blas_threads=1,rhs_compression="off",angle_batch_size=256))
        seconds=perf_counter()-start
    assert res["metadata"]["quality_gate"]["passed"]
    export_solver_result(res,str(path),source_path=path.with_suffix(".geo").name)
    return {"panels":res["metadata"]["panel_count"],"seconds":seconds,"max_relative_residual":res["metadata"]["residual_norm_max"]}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("checkout",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    args.output.mkdir(exist_ok=False)
    sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    from ghost_backend.io.solver_export import export_solver_result
    from ghost_backend.twod import solver
    text=(Path(__file__).parent/"fixtures/fine_polygon.geo").read_text()
    v=load_mesh(text)
    k=2*np.pi*2.65e9/C0
    rows={}
    fields={"angles_degrees":DEGREES}
    for m in (1,2,4):
        path=args.output/f"ghost_{m}.grim"
        row=reference(text,path,m,solver,parse_geometry,build_geometry_snapshot,cpu_allocation_scope,export_solver_result)
        with np.load(path) as z:
            for i,label in enumerate(z["polarizations"]):
                pol={"VV":"TE","HH":"TM"}[str(label)]
                b=z["rcs_complex"][:,0,0,i].copy()
                name=f"ghost_{m}_{pol}"
                rows[name]=dict(row,previous_difference=relative(b,fields[f"ghost_{m//2}_{pol}"]) if m>1 else None)
                fields[name]=b
                print(name,rows[name],flush=True)
        (args.output/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    edge=np.roll(v,-1,axis=0)-v
    normals=np.column_stack([edge[:,1],-edge[:,0]])/np.linalg.norm(edge,axis=1)[:,None]
    # Train and check directly on every edge with disjoint edge-local fractions.
    xy=(v[:,None,:]+edge[:,None,:]*np.array([.24,.72])[None,:,None]).reshape(-1,2)
    norm=np.repeat(normals,2,axis=0)
    fracs=np.array([.007,.115,.417,.631,.903,.993])
    checks=(v[:,None,:]+edge[:,None,:]*fracs[None,:,None]).reshape(-1,2)
    cn=np.repeat(normals,len(fracs),axis=0)
    for count in (48,96,144):
        for delta in (.12,.24):
            base,_=samples(v,(np.arange(count)+.51)/count)
            inner,outer=(1-delta)*base,(1+delta)*base
            for pol,alpha in (("TE",EPS),("TM",MU)):
                start=perf_counter()
                A,b=boundary_system(xy,norm,inner,outer,k,alpha)
                scale=np.linalg.norm(A,axis=0)
                u,s,vh=linalg.svd(A/scale,full_matrices=False,check_finite=False)
                rank=int(np.sum(s>s[0]*1e-13))
                coeff=(vh[:rank].conj().T@((u[:,:rank].conj().T@b)/s[:rank,None]))/scale[:,None]
                amp=-4j*np.sum(coeff[:count]*np.exp(1j*k*inner@DIRECTION),axis=0)
                V,vb=boundary_system(checks,cn,inner,outer,k,alpha)
                du,dg=np.split(V@coeff-vb,2,axis=0)
                name=f"fine_{pol}_{count}_{delta:g}"
                fields[name]=amp
                rows[name]=dict(error=relative(amp,fields[f"ghost_4_{pol}"]),seconds=perf_counter()-start,
                                field_jump_peak=float(np.max(abs(du))),flux_jump_peak=float(np.max(abs(dg))),
                                flux_jump_rms=float(np.sqrt(np.mean(abs(dg)**2))),rank=rank,unknowns=2*count,
                                condition=float(s[0]/s[-1]),retained_condition=float(s[0]/s[rank-1]))
                print(name,rows[name],flush=True)
                (args.output/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    np.savez_compressed(args.output/"fields.npz",**fields)

if __name__=="__main__":
    main()
