"""Auxiliary geometry and flux diagnostics on the literal, nearly parallel gaps."""
import numpy as np
from shapely.geometry import LineString
from skfem import FacetBasis,InteriorFacetBasis
from mesh import parse

def prepare(path,m,basis,rid,tags,k,unit=1.):
    edges,media=parse(path,unit)
    candidates=[]
    for i,(a,b,l0,r0) in enumerate(edges):
        v=b-a;length=np.linalg.norm(v);e=v/length
        for c,d,l1,r1 in edges[i+1:]:
            w=d-c
            if abs(e[0]*w[1]-e[1]*w[0])>1e-8*np.linalg.norm(w):continue
            dn=c-a-((c-a)@e)*e
            gap=np.linalg.norm(dn);end=np.sort([(c-a)@e,(d-a)@e]);lo=max(0.,end[0]);hi=min(length,end[1])
            if not 1e-10<gap<min(.04*(hi-lo),.025*2*np.pi/k):continue
            if not ({l0,r0}&{l1,r1})-{-1}:continue
            candidates.append((hi-lo,gap,a+lo*e,a+hi*e,e,dn))
    if not candidates:raise ValueError('no long near-parallel gap')
    span,gap,v0,v1,tan,dn=max(candidates,key=lambda x:x[0])
    pts=m.p.T[m.facets.T];mid=pts.mean(axis=1)
    dist=(mid-v0)@(dn/gap);along=(mid-v0)@tan
    fp=[]
    for at in (0.,gap):
        # Restrict to the actual tagged physical face, not an interior triangle edge.
        hit=(abs(dist-at)<1e-10)&(along>=-1e-10)&(along<=span+1e-10)&np.isin(tags,[1,2])
        seg=m.facets[:,hit]
        fp.append(np.linalg.norm(m.p[:,seg[1]]-m.p[:,seg[0]],axis=0))
    # Weak FE assembly balances integrated flux. Pointwise jumps of the reconstructed
    # total-field flux are sampled independently along internal element faces.
    keep=(along>2*gap)&(along<span-2*gap)&(dist>-.01*gap)&(dist<1.01*gap)
    inner=np.where(keep&(m.f2t[1]>=0))[0];pec=np.where(keep&(tags==2))[0]
    find=m.element_finder()
    across=[]
    for s in np.linspace(.11,.89,19):
        point=v0+s*(v1-v0)+np.linspace(.001,.999,73)[:,None]*dn
        cells=find(*point.T)
        across.append(len(np.unique(cells)))
    groups=[]
    for kind,ids in [('interior',inner),('metal',pec)]:
        if not len(ids):continue
        sides=[]
        for side in range(2 if kind=='interior' else 1):
            if kind=='interior':
                b=InteriorFacetBasis(m,basis.elem,facets=ids,dofs=basis.dofs,intorder=8,side=side)
            else:b=FacetBasis(m,basis.elem,facets=ids,dofs=basis.dofs,intorder=8)
            # scikit-fem uses the same normal orientation on both sides of an interior facet.
            g=np.asarray([np.sum(f[0].grad*b.normals,axis=0) for f in b.basis])
            med=rid[m.f2t[side,ids]]
            sides.append((b.element_dofs,g,med))
        groups.append((kind,sides))
    dofs=np.unique(np.concatenate([s[0].ravel() for _,sides in groups for s in sides]))
    rec=dict(gap_m=float(gap),span_m=float(span),
        max_facing_triangle_edge_to_gap=[float(max(arr)/gap) for arr in fp],
        sampled_triangles_across_gap_range=[min(across),max(across)],
        sampled_inner_edges=len(inner),sampled_conductor_edges=len(pec))
    return dofs,groups,rec

def evaluate(held,groups,global_ids,modes,material,k,pol):
    where={i:j for j,i in enumerate(global_ids)}
    max_jump=0.;max_bc=0.
    for kind,sides in groups:
        if kind=='metal' and pol=='TM':continue # zero Dirichlet imposed identically
        jumps=0
        for sign,(ids,g,med) in zip((1.,-1.),sides):
            idx=np.asarray([[where[x] for x in row] for row in ids])
            c=np.array([1./material[i][0 if pol=='TE' else 1] for i in med])
            jumps+=sign*np.einsum('req,red,e->eqd',g,held[idx],c,optimize=True)
        # Coefficients are generated for a unit incident plane wave at all 180 angles.
        val=float(np.max(abs(jumps@modes))/k)
        if kind=='metal':max_bc=max(max_bc,val)
        else:max_jump=max(max_jump,val)
    return dict(max_internal_flux_jump_over_incident_gradient=max_jump,
                max_PEC_Neumann_flux_over_incident_gradient=max_bc if pol=='TE' else None)
