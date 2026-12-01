"""Native dielectric Galerkin high-level far-block screen on the old 32768-DOF star.

Charges all exact entries, including those used to compute ranks. This is an SVD
diagnostic of a submatrix, not a butterfly construction or speed benchmark.
"""
import argparse
import json
from pathlib import Path
import resource
import sys
from time import perf_counter
from types import SimpleNamespace
import numpy as np
from scipy.linalg import svdvals

p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('star_block.json'));p.add_argument('--samples',type=int,default=768);args=p.parse_args()
sys.path.insert(0,str(args.root/'tools/GHOST'))
from ghost_backend.compressed.hmatrix import ClusterTree,support_radius
from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.compressed.scaling import compression_scales
from ghost_backend.execution.cpu import CPUState,_STATE
from ghost_backend.execution.options import execution_scope,cpu_allocation_scope
from ghost_backend.twod.geometry import LinearNode,LinearElement,LinearMesh

def quantile_sample(ordered, n, count, seed):
    # Preserve both coincident trace unknowns, plus their physical spatial order.
    phys=ordered%n
    _,uniqpos=np.unique(phys,return_index=True)
    phys=phys[np.sort(uniqpos)]
    assert len(ordered)==2*len(phys)
    slots=[v for v in np.array_split(phys,count//2)]
    rng=np.random.default_rng(seed)
    nodes=np.array([v[rng.integers(len(v))] for v in slots]);return np.c_[nodes,nodes+n].ravel()

def main():
    clock=perf_counter();n=16384;t=np.linspace(0,2*np.pi,n,endpoint=False);r=1+.2*np.cos(5*t);xy=np.c_[r*np.cos(t),r*np.sin(t)]
    nodes=[LinearNode(v,(i,0)) for i,v in enumerate(xy)];els=[]
    for i,u in enumerate(xy):
        j=(i+1)%n;v=xy[j]-u;length=np.linalg.norm(v);tg=v/length
        els.append(LinearElement('body',2,0,0,0,(i,j),u,xy[j],(u+xy[j])/2,tg,np.array([-tg[1],tg[0]]),length,i))
    mesh=LinearMesh(nodes,els);coords=np.tile(xy,(2,1));tree=ClusterTree(coords,support_radius(mesh,coords),256)
    far,near=tree.partition(1.); assert len(far)==246 and len(near)==128
    winner=max(far,key=lambda it:(sum(tree.size(j) for j in far[it])*tree.size(it),-it))
    # Deterministic spatial order on the row, then the partners along the source tree's ordering.
    rows_all=tree.order[tree.start[winner]:tree.stop[winner]]
    groups=[tree.order[tree.start[j]:tree.stop[j]] for j in far[winner]]
    cols_all=np.concatenate(groups)
    seeds=(20261201,20261202); rows=quantile_sample(rows_all,n,args.samples,seeds[0]);cols=quantile_sample(cols_all,n,args.samples,seeds[1]);
    info=SimpleNamespace(mu_minus=1.,mu_plus=1.,eps_minus=1.,eps_plus=3.-.08j,k_plus=320.*np.sqrt(3.-.08j),k_minus=320.,plus_region=1,minus_region=0)
    out={'geometry':'dielectric-star32k','base_wavenumber':320,'interior_permittivity':[3.,-.08],'full_list':{'node':int(winner),'depth':int(tree.level[winner]),'row_count':int(len(rows_all)),'column_count':int(len(cols_all)),'partner_sizes':[len(g) for g in groups]},'sample_shape':[len(rows),len(cols)],'sample_seeds':list(seeds),'values':{},'setup_geometry_tree_seconds':perf_counter()-clock,'BLAS_threads':1}
    saved={'rows':rows,'columns':cols,'far_row_ids':rows_all,'far_column_ids':cols_all}
    state=CPUState(kernel_only=True);state.reuse_operators=False
    with _STATE.override(state),cpu_allocation_scope(1),execution_scope({'assembly_threads':1,'blas_threads':1}):
        for pol in ('TE','TM'):
            t0=perf_counter();o=NativeOracle(mesh,[info],pol,320.,'dielectric');rr,cc,policy=compression_scales(o); t1=perf_counter()
            # Each native oracle call respects the production workspace limit.
            a=np.concatenate([o.get(row_ids,cols) for row_ids in np.array_split(rows,4)])
            t2=perf_counter(); scaled=a*rr[rows,None]*cc[None,cols]
            np.save(args.out.with_suffix('.'+pol+'.npy'),scaled)
            np.save(args.out.with_suffix('.'+pol+'_rscale.npy'),rr[rows])
            np.save(args.out.with_suffix('.'+pol+'_cscale.npy'),cc[cols])
            saved[pol+'_values_128']=a[::max(1,len(rows)//128),::max(1,len(cols)//128)]
            out['values'][pol]=dict(scaling=policy,oracle_init_seconds=t1-t0,exact_query_seconds=t2-t1,oracle_calls=o.calls,exact_coefficients=o.entries)
    out['wall_seconds']=perf_counter()-clock
    out['process_peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    np.savez_compressed(args.out.with_suffix('.npz'),**saved)
if __name__=='__main__':main()
