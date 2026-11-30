"""Oversampled outgoing fundamental solution collocation, in GHOST phase convention."""
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from scipy import linalg, special
import ellipse_spec
from holdout_cases import CASES

ROOT = Path(__file__).resolve().parent
ANGLES = np.arange(0, 360, 2.)
DIR = np.stack([np.cos(np.deg2rad(ANGLES)), np.sin(np.deg2rad(ANGLES))])
C0 = 299792458.
AIR = (1+0j, 1+0j)

@dataclass
class Boundary:
    center: np.ndarray
    radius: float
    vertices: object
    outside: int
    inside: int  # -1 = PEC

    def points(self, count, shift, check=False):
        if self.vertices is None:
            t = 2*np.pi*(np.arange(count)+shift)/count
            normals = np.column_stack((np.cos(t), np.sin(t)))
            return self.center + self.radius*normals, normals
        # Piecewise constant normal, exactly on each flat side. Keep held-out points
        # both throughout the sides and much closer to the corners than training.
        verts = self.vertices
        per_edge = int(np.ceil(count/len(verts)))
        t = (np.arange(per_edge)+shift)/per_edge
        if check:
            t = np.unique(np.r_[t, np.geomspace(1e-5,0.03,7), 1-np.geomspace(1e-5,0.03,7)])
        d = np.roll(verts,-1,axis=0)-verts
        normals = np.column_stack([d[:,1],-d[:,0]])/np.linalg.norm(d,axis=1)[:,None]
        return (verts[:,None,:]+t[None,:,None]*d[:,None,:]).reshape(-1,2), np.repeat(normals,len(t),axis=0)

def geometry(name):
    def disk(center, radius, outside, inside):
        return Boundary(np.asarray(center,float), radius, None, outside, inside)
    if name.startswith(('ellipse','slender15')) or name in CASES:
        frequency,axes=ellipse_spec.configuration(name)
        class SmoothEllipse(Boundary):
            def points(self,count,shift,check=False):
                return ellipse_spec.ellipse_points(count,shift,axes)
            def confocal_sources(self,count,delta):
                focal=np.sqrt(axes[0]**2-axes[1]**2)
                u=np.arctanh(axes[1]/axes[0])*(1+delta)
                displaced=focal*np.array([np.cosh(u),np.sinh(u)])
                return ellipse_spec.ellipse_points(count,.37,displaced)[0]
        if '-' not in name:
            edge=SmoothEllipse(ellipse_spec.CENTER,0,None,0,1)
        else:
            class FacetedEllipse(Boundary):
                def source_points(self,count):
                    # Artificial sources may be placed on fewer points than the literal
                    # number of sides. Evaluate the literal perimeter by arc length.
                    v=self.vertices
                    d=np.roll(v,-1,axis=0)-v
                    h=np.linalg.norm(d,axis=1)
                    dist=np.r_[0.,np.cumsum(h)]
                    t=dist[-1]*(np.arange(count)+.37)/count
                    j=np.searchsorted(dist,t,side="right")-1
                    return v[j]+((t-dist[j])/h[j])[:,None]*d[j]
            edge=FacetedEllipse(ellipse_spec.CENTER,0,ellipse_spec.vertices(int(name[8:])),0,1)
        eps,mu=CASES[name][2:] if name in CASES else (ellipse_spec.EPS,ellipse_spec.MU)
        return frequency,[AIR,(eps,mu)],[edge]
    if name in ('pair', 'close'):
        gap = 0.010 if name=='pair' else 0.00025
        c = np.array([-.021,.006])
        return 5., [AIR, (3.2-.14j, 1.15-.03j)], [
            disk(c,.012,0,-1), disk(c+(.021+gap)*np.array([.8,.6]),.009,0,1)]
    if name in ('coated','thin'):
        center=[.011,-.007]
        return 5., [AIR, (2.6-.12j,1.15-.04j)], [
            disk(center,.05,0,1), disk(center,.035 if name=='coated' else .04975,1,-1)]
    if name=='polygon':
        spec=json.loads((ROOT/'fixtures/asymmetric.json').read_text())
        edges=[]
        for field,outer,inner in [('outer_ccw',0,1),('core_ccw',1,-1)]:
            v=np.array(spec[field])
            # This specific convex polygon may be contracted about its mean without
            # putting sources on the physical side of the represented region.
            d=np.roll(v,-1,axis=0)-v; r=v.mean(axis=0)-v
            assert np.all(d[:,0]*r[:,1]-d[:,1]*r[:,0]>0)
            edges.append(Boundary(v.mean(axis=0),0,v,outer,inner))
        return spec['frequency_ghz'], [AIR, (complex(*spec['eps_r']), complex(*spec['mu_r']))],edges
    raise ValueError(name)

def source_cloud(edges,count,delta,placement):
    chunks=[]
    for edge in edges:
        if placement=='confocal':
            chunks.append((edge.outside,edge.confocal_sources(count,-delta)))
            chunks.append((edge.inside,edge.confocal_sources(count,delta)))
            continue
        base=edge.source_points(count) if hasattr(edge,'source_points') else edge.points(count,.37)[0]
        chunks.append((edge.outside, edge.center+(1-delta)*(base-edge.center)))
        if edge.inside>=0:
            chunks.append((edge.inside, edge.center+(1+delta)*(base-edge.center)))
    return chunks

def sample_matrix(edges, media, sources, k, count, shift, pol, check=False):
    widths=[len(xy) for _,xy in sources]
    slices=np.cumsum([0]+widths)
    matrices=[]; incidents=[]
    for edge in edges:
        xy,normal=edge.points(count,shift,check)
        inc=np.exp(1j*k*xy@DIR) if edge.outside==0 else np.zeros((len(xy),len(ANGLES)), complex)
        inc_flux=1j*(normal@DIR)*inc
        value=np.zeros((len(xy),slices[-1]),complex)
        flux=np.zeros_like(value)
        for j,(region,src) in enumerate(sources):
            if region not in (edge.outside,edge.inside): continue
            eps,mu=media[region]
            wave=k*np.sqrt(eps*mu); alpha=eps if pol=='TE' else mu
            offset=xy[:,None,:]-src[None,:,:]
            dist=np.linalg.norm(offset,axis=2)
            if np.any(dist==0):
                raise ValueError('source on collocation contour')
            nproj=np.einsum('ijk,ik->ij',offset,normal)/dist
            sign=1. if region==edge.outside else -1.
            block=slice(slices[j],slices[j+1])
            value[:,block]=sign*special.hankel2(0,wave*dist)
            flux[:,block]=-sign*wave/(alpha*k)*special.hankel2(1,wave*dist)*nproj
        if edge.inside>=0 or pol=='TM':
            matrices.append(value); incidents.append(-inc)
        if edge.inside>=0 or pol=='TE':
            matrices.append(flux); incidents.append(-inc_flux)
    return np.vstack(matrices),np.vstack(incidents)

def solve(name,count,delta,placement="radial"):
    frequency,media,edges=geometry(name)
    k=2*np.pi*frequency*1e9/C0
    chunks=source_cloud(edges,count,delta,placement)
    src=np.concatenate([v for _,v in chunks])
    air=np.concatenate([np.full(len(v),r==0) for r,v in chunks])
    phase=np.exp(1j*k*src[air]@DIR)
    fields={}; info={}
    for pol in ('TE','TM'):
        A,b=sample_matrix(edges,media,chunks,k,2*count,.42,pol)
        scale=np.linalg.norm(A,axis=0)
        u,s,vh=linalg.svd(A/scale,full_matrices=False,check_finite=False)
        retained=s>1e-13*s[0]
        coef=(vh[retained].conj().T@((u[:,retained].conj().T@b)/s[retained,None]))/scale[:,None]
        fields[pol]=-4j*np.sum(coef[air]*phase,axis=0)
        Ac,bc=sample_matrix(edges,media,chunks,k,3*count,.719,pol,True)
        residual=np.max(np.abs(Ac@coef-bc),axis=0)
        fields['heldout_'+pol]=residual
        info[pol]=dict(unknowns=A.shape[1],fit_rows=A.shape[0],check_rows=Ac.shape[0],
                       condition=float(s[0]/s[-1]),retained_rank=int(retained.sum()),
                       fitted_max=float(np.max(np.abs(A@coef-b))),heldout_max=float(max(residual)))
    return fields,info
