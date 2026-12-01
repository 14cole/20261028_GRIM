"""Reconstruct the exact Automatic physical mesh and test native coefficients on a bad far list."""
import argparse,hashlib,json,os,sys
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('degree',type=int);p.add_argument('cluster',type=int);p.add_argument('row',type=int);p.add_argument('--geometry-only',action='store_true');p.add_argument('--known-mesh',type=Path,default=here.parent/'automatic/results/nested-operators.json');a=p.parse_args()
study=Path(os.environ['SPARSE_STUDY']).resolve()
sys.path[:0]=[str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'),str(study),str(study.parents[1]/'claude-2026-11-30/survey-rebuttal'),str(study.parents[1]/'claude-2026-11-30/precision-review')]
import fx,multi,shapes
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import regions
from ghost_backend.twod.assembly.scatter import assemble_pair
from ghost_backend.compressed.regional_coefficients import PairedOracle
import ghost_backend.compressed.hmatrix as hm
known=json.loads(a.known_mesh.read_text())
n={2:3501,3:5247}[a.degree];record=next(t for t in known if t['unknowns']==n)
tally={};out=here/'results'/f'p{a.degree}_target'
class Checked(Exception):pass
def examine(mesh,infos,pol,oo,so):
    src=PairedOracle(mesh,infos,infos,32,oo,so)
    assert src.n==n
    xy=regions.dof_coordinates(mesh,src.oracles[0].layout)
    h=hm.HMatrixOperator(src.oracles[0],xy,hm.support_radius(mesh,xy),assemble=False)
    digest=lambda x:hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
    fp={'nodes':digest([node.xy for node in mesh.nodes]),'elements':digest([[e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids] for e in mesh.elements]),'order':digest(h.order)}
    assert all(v==record['physical_mesh'][k] for k,v in fp.items())
    far,_=h.tree.partition(h.eta)
    rows=np.arange(h.tree.start[a.cluster],h.tree.stop[a.cluster]); assert a.row in rows
    cols=hm._range_ids(hm._ranges(h.tree,far[a.cluster]))
    if a.geometry_only:
        from ghost_backend.twod.formulations.combined_regions import couplings
        layout=src.oracles[0].layout;couplings(mesh,layout)
        junctions=[np.array(j['point']) for js in layout.get('combined_junctions',{}).values() for j in js]
        prof=np.load(a.known_mesh.parent/f'nested-rows-{n}.npz')['normalized_far_row_errors']
        worst=np.argsort(-prof.max(axis=(0,1)))[:20]
        listing=[]
        for r in worst:
            physical=int(h.order[r]);point=xy[physical]
            for (mi,side),(off,count) in layout['dof_map'].items():
                if off<=physical<off+count:
                    iface=layout['ifaces'][mi]
                    node=iface['nodes'][physical-off]
                    support=[int(e) for e in iface['eids'] if node in mesh.elements[e].node_ids]
                    local_positions=[list(mesh.elements[e].node_ids).index(node) for e in support]
                    pieces=[dict(id=e,p0=mesh.elements[e].p0.tolist(),p1=mesh.elements[e].p1.tolist(),length_m=float(mesh.elements[e].length)) for e in support]
                    listing.append(dict(tree=int(r),global_dof=physical,xy=point.tolist(),side=side,interface=[iface['r_m'],iface['r_p']], local_element_indices=local_positions,support_elements=pieces,distance_to_junction_m=min([float(np.linalg.norm(point-v)) for v in junctions],default=None),
                                        max_normalized_discrepancy=float(prof[:,:,r].max())))
        tally.update(unknowns=n,physical_hashes=fp,junctions=[v.tolist() for v in junctions],list=listing)
        Path(str(out)+'-geometry.json').write_text(json.dumps(tally,indent=2)+'\n')
        print(n, listing[:2],flush=True);raise Checked()
    native=assemble_pair(mesh,infos,oo,so)
    raw={};table={}
    rng=np.random.default_rng(733)
    for lbl,(m,_) in zip(('TE','TM'),native):
        raw[lbl+'_dense']=m[np.ix_(h.order[rows],h.order[cols])]
    fetch=hm._Fetcher(src,h.order,lambda:None)
    for q,rsel,csel in [
            ('list',[rows],[cols]),
            ('shuffled',np.array_split(rng.permutation(rows),3),np.array_split(rng.permutation(cols),4)),
            ('isolated',[np.array([a.row])],[cols]),
            ('one_column',[rows],np.array_split(cols, min(len(cols),8))),
        ]:
        full=q!='isolated'; rr=rows if full else np.array([a.row]); bank=np.zeros((2,len(rr),len(cols)),complex)
        i={int(v):j for j,v in enumerate(rr)};j={int(v):i for i,v in enumerate(cols)}
        for r in rsel:
            for c in csel:
                vals=fetch(r,c)
                for idx,v in enumerate(vals):bank[idx][np.ix_([i[k] for k in r],[j[k] for k in c])]=v
        for ip,(name,(m,_)) in enumerate(zip(('TE','TM'),native)):
            d=raw[name+'_dense'] if full else m[np.ix_(h.order[rr],h.order[cols])]
            diff=abs(bank[ip]-d);fullnorm=abs(m).sum(axis=1).max()
            table[name+'_'+q]=dict(maxabs=float(diff.max()),worst_row_over_dense_norm=float(diff.sum(axis=1).max()/fullnorm),target_row_over_dense_norm=float(diff[np.flatnonzero(rr==a.row)[0]].sum()/fullnorm))
            raw[name+'_'+q]=bank[ip]
    for i in (0,len(cols)//2,len(cols)-1):
        values=fetch(np.array([a.row]),cols[i:i+1])
        for ip,name in enumerate(('TE','TM')):raw[name+f'_singleton_{i}']=values[ip]
    raw.update(tree_rows=rows,tree_cols=cols,physical_rows=h.order[rows],physical_cols=h.order[cols])
    tally.update(degree=a.degree,cluster=a.cluster,target_tree_row=a.row,physical_row=int(h.order[a.row]),unknowns=n,panels=len(mesh.elements),physical_hashes=fp,counts=table)
    np.savez_compressed(str(out)+'.npz',**raw);Path(str(out)+'.json').write_text(json.dumps(tally,indent=2)+'\n')
    print(n,a.cluster,[table['TM_'+lbl]['worst_row_over_dense_norm'] for lbl in ('list','shuffled','isolated')],flush=True)
    raise Checked()
regions.assemble_system=examine
s=build_geometry_snapshot(*parse_geometry(multi.geo(*shapes.mixed(),density=40)))
s.update(_2d_hp_coarsening=8.,_2d_hp_refinements={})
try:
 with cpu_allocation_scope(1):
    solver.solve_monostatic_rcs_2d(s,[24.],list(np.arange(0.,360.,2.)),geometry_units='meters',strict_quality_gate=True,
      execution_options=dict(efficient_defaults(),factorization='dense',mesh_strategy='local',basis_order=a.degree,blas_threads=1,assembly_threads=1))
except Checked:pass
assert tally
