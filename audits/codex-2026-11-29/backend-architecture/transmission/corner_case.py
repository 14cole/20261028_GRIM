"""Compare optional corner source clusters on the exact edges of the 12-sided dielectric."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy import linalg
from transmission import C0, EPS, MU, CENTER, DEGREES, DIRECTION, boundary, boundary_system, vertices, relative


def graded_boundary(count, shift):
    v = vertices()
    edges = np.roll(v, -1, axis=0)-v
    normal = np.column_stack([edges[:,1], -edges[:,0]]) / np.linalg.norm(edges, axis=1)[:,None]
    t = .5*(1-np.cos(np.pi*(np.arange(count)+shift)/count))
    return (v[:,None,:]+edges[:,None,:]*t[None,:,None]).reshape(-1,2), np.repeat(normal,count,axis=0)


def sources(tiers):
    v = vertices()
    edge = np.roll(v, -1, axis=0)-v
    edge_lengths = np.linalg.norm(edge, axis=1)
    normals = np.column_stack([edge[:,1], -edge[:,0]]) / edge_lengths[:,None]
    bisectors = np.roll(normals,1,axis=0)+normals
    bisectors /= np.linalg.norm(bisectors,axis=1)[:,None]
    local_size = np.minimum(edge_lengths,np.roll(edge_lengths,1))
    # For a cluster at an end, halve the distance at each tier. The two sets
    # straddle the interface along the local outward/inward bisectors.
    steps = .30*local_size[:,None]*.5**np.arange(tiers)[None,:]
    offsets = bisectors[:,None,:]*steps[:,:,None]
    xy,_ = boundary("polygon",48,.51)
    ins = np.vstack([CENTER+.82*(xy-CENTER), (v[:,None,:]-offsets).reshape(-1,2)])
    outs = np.vstack([CENTER+1.18*(xy-CENTER), (v[:,None,:]+offsets).reshape(-1,2)])
    return ins,outs


def inside(points):
    """Even-odd ray crossing checks that all sources are outside their physical region."""
    v = vertices()
    x, y = points.T
    flags = np.zeros(len(points),dtype=bool)
    for (x0,y0),(x1,y1) in zip(v,np.roll(v,-1,axis=0)):
        if y0 != y1:
            flags ^= ((y0>y)!=(y1>y)) & (x < (x1-x0)*(y-y0)/(y1-y0)+x0)
    return flags


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    k=2*np.pi*4e9/C0
    records={}
    outputs={"angles_degrees":DEGREES}
    for tiers in (0,3,6,9):
        ins,outs=sources(tiers)
        assert np.all(inside(ins)) and not np.any(inside(outs))
        per_edge=len(ins)//12
        z,normal=graded_boundary(3*per_edge,.5)
        check,ncheck=graded_boundary(7*per_edge,.317)
        uniform,nu=boundary("polygon",12*7*per_edge,.217)
        for pol,alpha in (("TE",EPS),("TM",MU)):
            start=perf_counter()
            A,b=boundary_system(z,normal,ins,outs,k,alpha)
            scale=np.linalg.norm(A,axis=0)
            u,s,vh=linalg.svd(A/scale,full_matrices=False,check_finite=False)
            rank=int(np.sum(s>s[0]*1e-13))
            coeff=(vh[:rank].conj().T@((u[:,:rank].conj().T@b)/s[:rank,None]))/scale[:,None]
            amp=-4j*np.sum(coeff[:len(ins)]*np.exp(1j*k*(ins@DIRECTION)),axis=0)
            probes={}
            for label,points,normals in (("graded",check,ncheck),("uniform",uniform,nu)):
                V,vb=boundary_system(points,normals,ins,outs,k,alpha)
                a,b_flux=np.split(V@coeff-vb,2,axis=0)
                probes[label]=dict(points=len(points),field_peak=float(np.max(abs(a))),
                                  flux_peak=float(np.max(abs(b_flux))),flux_rms=float(np.sqrt(np.mean(abs(b_flux)**2))))
            key=f"{pol}_{tiers}"
            with np.load(args.reference) as archived:
                ref=archived[f"ghost_{pol}_32"]
            records[key]=dict(offsets=tiers,sources_per_region=len(ins),rank=rank,unknowns=2*len(ins),
                              condition=float(s[0]/s[-1]),retained_condition=float(s[0]/s[rank-1]),
                              elapsed_s=perf_counter()-start,error=relative(amp,ref),validation=probes)
            outputs[key]=amp
            print(key,records[key],flush=True)
            (args.output/"results.json").write_text(json.dumps(records,indent=2)+"\n")
    np.savez_compressed(args.output/"fields.npz",**outputs)

if __name__=="__main__":
    main()
