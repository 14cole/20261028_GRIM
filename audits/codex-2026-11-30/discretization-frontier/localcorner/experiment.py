"""Corner-compressed Helmholtz Nyström prototype for closed straight-sided PEC polygons."""
import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path

import numpy as np
from scipy import linalg, special
from scipy.interpolate import BarycentricInterpolator


def vertices(case):
    if case in ('L','Lwide'):
        shapes = [np.array([[0.,0.],[1.,0.],[1.,1.],[-1.,1.],[-1.,-1.],[0.,-1.]]) * (.16 if case=='Lwide' else .04)]
    elif case == 'square':
        shapes = [np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])*.04]
    elif case == 'twin':
        shapes = [np.array([[0,0],[.034,0],[.034,.012],[0,.012]]),
                  np.array([[.004,.0124],[.044,.0124],[.044,.026],[.004,.026]])]
    else:
        raise ValueError(case)
    return [coords+np.array([.0172,-.0091]) for coords in shapes]


def read_literal_pec(path):
    # Research reader for the provided clockwise closed TYPE 2 loops. Fail on
    # other shapes or materials rather than silently changing them.
    edges=[]
    kind=None
    for raw in path.read_text().splitlines():
        line=raw.strip()
        if not line:
            continue
        if line.lower().startswith("properties:"):
            kind=int(line.split()[1])
            if kind!=2:
                raise ValueError("only literal closed PEC lines supported")
        elif line[0] in "-.0123456789":
            vals=np.array([float(v) for v in line.split()])
            if kind!=2 or len(vals)!=4:
                raise ValueError(line)
            edges.append(vals.reshape(2,2))
    loops=[]
    current=[]
    for a,b in edges:
        if current and not np.array_equal(a,current[-1]):
            raise ValueError("unclosed polygon")
        if not current:
            current.append(a)
        current.append(b)
        if np.array_equal(current[0],current[-1]):
            verts=np.asarray(current[:-1])
            winding=np.sum(verts[:,0]*np.roll(verts[:,1],-1)-verts[:,1]*np.roll(verts[:,0],-1))
            if winding>=0:
                raise ValueError("expected clockwise exterior of PEC")
            loops.append(verts[::-1]); current=[]
    if current or not loops:
        raise ValueError("incomplete polygon")
    return loops


def coarse_grid(shapes, sub, face_sub=0):
    patches, regular = [], []
    identifier = 0
    for coords in shapes:
        vectors = np.roll(coords,-1,axis=0)-coords
        leng = np.linalg.norm(vectors,axis=1)
        norms = np.column_stack([vectors[:,1],-vectors[:,0]])/leng[:,None]
        n = np.maximum(3,np.ceil(leng/(.04/sub)-1e-10).astype(int))
        if face_sub:
            # Research rule for parallel external faces; this threshold is
            # specific to the 0.4 mm fixture. No occlusion/region classifier.
            for other in shapes:
                if other is coords:continue
                od=np.roll(other,-1,axis=0)-other
                olen=np.linalg.norm(od,axis=1)
                on=np.column_stack([od[:,1],-od[:,0]])/olen[:,None]
                for j,start in enumerate(coords):
                    t=vectors[j]/leng[j]
                    gap=(other-start)@norms[j]
                    gapend=(other+od-start)@norms[j]
                    lo=(other-start)@t
                    hi=(other+od-start)@t
                    overlap=np.minimum(leng[j],np.maximum(lo,hi))-np.maximum(0.,np.minimum(lo,hi))
                    facing=((on@norms[j])<-.9999)&(gap>0)&(gap<=.001)&(gapend>0)&(gapend<=.001)&(overlap>0)
                    if np.any(facing):
                        n[j]=max(n[j],int(np.ceil(leng[j]/(.04/face_sub)-1e-10)))
        steps=vectors/n[:,None]
        for j,x in enumerate(coords):
            i=(j-1)%len(coords)
            patches.append([(x,x-steps[i],norms[i],identifier+i),(x,x+steps[j],norms[j],identifier+j)])
            for idx in range(1,n[j]-1):
                regular.append((x+idx*steps[j],x+(idx+1)*steps[j],norms[j],identifier+j))
        identifier += len(coords)
    return patches, regular


def sample(panels, nodes, weights):
    a,b,n,edge=map(np.asarray,zip(*panels))
    x=(a[:,None,:]+(b-a)[:,None,:]*nodes[None,:,None]).reshape(-1,2)
    return x,np.repeat(n,len(nodes),axis=0),(np.linalg.norm(b-a,axis=1)[:,None]*weights).ravel(),np.repeat(edge,len(nodes))


def split(patch):
    outer=[]; inner=[]
    for a,b,n,edge in patch:
        m=(a+b)/2
        outer.append((m,b,n,edge)); inner.append((a,m,n,edge))
    return outer,inner


def subdivide(patch, d):
    if not d: return patch
    outer, inner=split(patch)
    return outer + subdivide(inner,d-1)


def operators(grid,k):
    # Exterior D trace and exterior d_n S trace. Same straight-edge kernels vanish.
    x,n,w,edge=grid
    dx=x[:,None,0]-x[None,:,0]
    dy=x[:,None,1]-x[None,:,1]
    r=np.hypot(dx,dy)
    mask=edge[:,None]!=edge[None,:]
    common=np.zeros_like(r,dtype=complex)
    common[mask]=-.5j*k*special.hankel2(1,k*r[mask])/r[mask]
    D=common*(dx*n[None,:,0]+dy*n[None,:,1])*w
    adj=common*(dx*n[:,None,0]+dy*n[:,None,1])*w
    return D,adj


def twin_cross_quadrature(mats,panels,grid,k,nodes,order):
    """Correct only near transfers between disconnected rectangle boundaries.

    The two rectangles each have four input edges. A mapped source integral
    resolves the physical gap, split at the closest point to the target. Keep
    every corner, basis function, incident angle and global collocation point.
    """
    x,nx,_,edge=grid
    q=len(nodes); gz,gw=np.polynomial.legendre.leggauss(order)
    u=(1+gz)/2;du=gw/2
    basis=BarycentricInterpolator(nodes,np.eye(q))
    corr=0
    for j,(a,b,ny,edge_id) in enumerate(panels):
        L=np.linalg.norm(b-a); tangent=(b-a)/L
        pos=x-a
        t=pos@tangent/L; h=pos@ny; c=np.clip(t,0,1)
        near=(edge//4!=edge_id//4) & (np.hypot((t-c)*L,h)<1.25*L)
        rows=np.flatnonzero(near)
        if not len(rows):continue
        c=c[rows,None]; offset=np.concatenate([-c*u**4,(1-c)*u**4],axis=1)
        B=basis((c+offset).ravel()).reshape((*offset.shape,q))
        wt=L*np.concatenate([c*(4*u**3*du),(1-c)*(4*u**3*du)],axis=1)
        proj=L*((t[rows,None]-c)-offset)
        signed=h[rows,None];r=np.hypot(proj,signed);r[wt==0]=1.
        cf=-.5j*k*special.hankel2(1,k*r)*wt/r
        nxproj=(nx[rows]@tangent)[:,None]*proj+(nx[rows]@ny)[:,None]*signed
        cols=np.arange(j*q,(j+1)*q)
        for matrix,projection in zip(mats,[signed,nxproj]):
            matrix[np.ix_(rows,cols)]=np.einsum('ij,ijp->ip',cf*projection,B)
        corr+=len(rows)
    return corr


def data(grid,k,directions):
    x,n,_,_=grid
    u=np.exp(1j*k*(x@directions.T))
    return [-2*u,2j*k*(n@directions.T)*u]


def field(grid,k,directions,mu,which):
    x,n,w,_=grid
    v=-np.exp(1j*k*(x@directions.T))*w[:,None]
    if which==0:
        v*=1j*k*(n@directions.T)
    return np.sum(v*mu,axis=0)


def corner_response(patch, d, q, k, nodes, weights, P):
    # Each level has two inner and two outer q-point panels.
    # Keep the interpolating recovery maps so the outgoing field can use the
    # original fine density at every Gauss node.
    def restore(p,d):
        if d==0:
            mats=operators(sample(p,nodes,weights),k)
            matrices=[linalg.solve(np.eye(2*q)+M, np.eye(2*q),check_finite=False) for M in mats]
            return matrices,matrices
        outer,inner=split(p)
        child,recovery=restore(inner,d-1)
        new_grid=sample(outer+inner,nodes,weights)
        mats=operators(new_grid,k)
        w0=sample(p,nodes,weights)[2]
        restriction=P.T*new_grid[2]/w0[:,None]
        answer,restore_map=[],[]
        for A,R,T in zip(mats,child,recovery):
            A[2*q:,2*q:]=0.
            A[:,2*q:]=A[:,2*q:]@R
            alpha=linalg.solve(np.eye(4*q)+A,P,check_finite=False)
            averaged=np.vstack([alpha[:2*q],R@alpha[2*q:]])
            answer.append(restriction@averaged)
            restore_map.append(np.vstack([alpha[:2*q],T@alpha[2*q:]]))
        return answer,restore_map
    return restore(patch,d)


def solve(args):
    q=args.order
    k=2*np.pi*args.ghz*1e9/299792458.
    angles=np.arange(0,360,2)
    directions=np.column_stack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
    nodes,weights=np.polynomial.legendre.leggauss(q)
    nodes=(1+nodes)/2
    weights=weights/2
    cpanels, regular=coarse_grid(read_literal_pec(args.geo),args.sub,getattr(args,"face_sub",0))
    coarse=[p for patch in cpanels for p in patch]+regular
    fine=[p for patch in cpanels for p in subdivide(patch,args.depth)]+regular
    fg=sample(fine,nodes,weights)
    cg=sample(coarse,nodes,weights)
    fields=[]
    corrected_pairs=0
    cross_order=getattr(args,"cross_order",0)
    if cross_order and args.case!="twin":raise ValueError("two distinct rectangles required")
    diagnostics = {}
    def system_solve(A, b, idx):
        if not args.diagnostics:
            return linalg.solve(A,b,check_finite=False)
        lu,piv=linalg.lu_factor(A,check_finite=False)
        sol=linalg.lu_solve((lu,piv),b,check_finite=False)
        rcond,info=linalg.lapack.get_lapack_funcs('gecon',(A,))(lu,linalg.norm(A,1))
        if info!=0:
            raise RuntimeError(info)
        diagnostics['TM' if idx==0 else 'TE']={'condition_1_estimate':float(1/rcond),'relative_rhs_residual':float(linalg.norm(A@sol-b)/linalg.norm(b))}
        return sol
    if args.method=='full':
        mats=operators(fg,k)
        if cross_order:corrected_pairs=twin_cross_quadrature(mats,fine,fg,k,nodes,cross_order)
        for idx,(A,b) in enumerate(zip(mats,data(fg,k,directions))):
            A.flat[::len(A)+1]+=1
            mu=system_solve(A,b,idx)
            fields.append(field(fg,k,directions,mu,idx))
    else:
        basis=BarycentricInterpolator(nodes,np.eye(q))
        zero=np.zeros((q,q))
        O=basis((1+nodes)/2); I=basis(nodes/2)
        P=np.block([[O,zero],[zero,O],[I,zero],[zero,I]])
        C=[corner_response(p,args.depth,q,k,nodes,weights,P) for p in cpanels]
        mats=operators(cg,k)
        if cross_order:corrected_pairs=twin_cross_quadrature(mats,coarse,cg,k,nodes,cross_order)
        for idx,(A,b) in enumerate(zip(mats,data(cg,k,directions))):
            for j,(R,T) in enumerate(C):
                cols=slice(2*q*j,2*q*(j+1))
                A[cols,cols]=0
                A[:,cols]=A[:,cols]@R[idx]
            A.flat[::len(A)+1]+=1
            smooth=system_solve(A,b,idx)
            chunks=[t[idx]@smooth[2*q*j:2*q*(j+1)] for j,(_,t) in enumerate(C)]
            mu=np.vstack(chunks+[smooth[2*q*len(C):]])
            fields.append(field(fg,k,directions,mu,idx))
    return angles,fields,{'global_dofs_per_channel':len(fg[0]) if args.method=='full' else len(cg[0]),
        'reconstructed_nodes':len(fg[0]),'corner_count':len(cpanels), 'corrected_target_panel_pairs':corrected_pairs,'cross_order':cross_order,'face_sub':getattr(args,'face_sub',0), 'diagnostics':diagnostics,'largest_local_solve':(4*q if args.depth else 2*q) if args.method=='rcip' else 0}


def file_text(case,n,face_sub=0):
    lines=['Title: '+case]
    for loop,ccw in enumerate(vertices(case)):
        x=ccw[::-1]
        for j,(a,b) in enumerate(zip(x,np.roll(x,-1,axis=0))):
            resolution=n
            if face_sub:
                if case!="twin":raise ValueError("twin facing-face control only")
                if (loop,j) in [(0,0),(1,2)]:resolution=face_sub
            count=max(1,int(np.ceil(resolution*np.linalg.norm(b-a)/.04-1e-10)))
            lines.extend([f'Segment: obj{loop}_edge{j}',f'properties: 2 {count} 0 0 0',' '.join(format(v,'.17g') for v in [*a,*b])])
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])


def ghost(args):
    sys.path.insert(0,str(Path(args.checkout).resolve()/'tools/GHOST'))
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    from ghost_backend.io.solver_export import export_solver_result
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.runs.setup import two_d_request, DEFAULT_QUALITY
    from ghost_backend.execution.options import cpu_allocation_scope
    angles=np.arange(0,360,2)
    geo=args.geo
    snap,folder=load_geometry_snapshot(str(geo.resolve()),{})
    if args.method=='stock':
        req=two_d_request([args.ghz],angles,'meters',True,'standard','monostatic',None)
        with cpu_allocation_scope(1):
            ans=solve_monostatic_rcs_2d_certified(snap,[args.ghz],angles.tolist(),geometry_units='meters',material_base_dir=folder,
                mesh_convergence_policy=accuracy_target_policy('standard'),quality_thresholds=DEFAULT_QUALITY,
                solver_method=req['solver_method'],execution_options=dict(req['execution_options'],assembly_threads=1,blas_threads=1))
    else:
        opts=dict(mesh_strategy='global',mesh_grading=True,basis_order=3,assembly_threads=1,
                  blas_threads=1,factorization='dense',rhs_compression='off',angle_batch_size=256)
        with cpu_allocation_scope(1):
            ans=solve_monostatic_rcs_2d(snap,[args.ghz],angles.tolist(),geometry_units='meters',material_base_dir=folder,
                                     strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
    out=args.out.with_suffix('.grim')
    export_solver_result(ans,str(out),source_path=geo.name)
    with np.load(out,allow_pickle=False) as z:
        assert list(z['polarizations'])==['VV','HH']
        fields=[z['rcs_complex'][:,0,0,i] for i in [1,0]]
    return angles,fields,{'panels':ans['metadata']['panel_count'],'galerkin_degree':ans['metadata']['polynomial_degree'],
                    'global_dofs_per_channel':ans['metadata'].get('dense_largest_system'), 'quality':ans['metadata']['quality_gate']['passed']}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=['L','Lwide','twin','square']);p.add_argument('method',choices=['rcip','full','ghost','stock'])
    p.add_argument('sub',type=int);p.add_argument('depth',type=int);p.add_argument('order',type=int);p.add_argument('ghz',type=float)
    p.add_argument('out',type=Path);p.add_argument('--checkout');p.add_argument('--diagnostics',action='store_true');p.add_argument('--cross-order',type=int,default=0);p.add_argument('--face-sub',type=int,default=0)
    args=p.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.geo=args.out.with_suffix('.geo')
    geometry = file_text(args.case,args.sub,args.face_sub if args.method=="ghost" else 0)
    if args.method!='ghost':
        import re
        geometry=re.sub(r"properties: 2 [0-9]+ ", "properties: 2 0 ", geometry)
    args.geo.write_text(geometry)
    t=time.perf_counter()
    angles,fields,record=ghost(args) if args.method in ('ghost','stock') else solve(args)
    np.savez_compressed(args.out.with_suffix('.npz'),angles=angles,TM=fields[0],TE=fields[1])
    record.update({key:getattr(args,key) for key in ('case','method','sub','depth','order','ghz')})
    record['compute_output_s']=time.perf_counter()-t
    record['process_peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    args.out.with_suffix('.json').write_text(json.dumps(record,indent=2,default=str)+'\n')
    print(json.dumps(record,default=str),flush=True)
