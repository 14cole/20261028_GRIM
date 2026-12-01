"""Reconstruct historic star block shapes only and bound the payload at rank >=48.

Requires a checkout of GHOST with ClusterTree and a record with event.compressed.
No coefficient assembly, fitting of a rank to an individual block or solve.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('large_rank_bound.json'));p.add_argument('records',type=Path,nargs='+');a=p.parse_args()
sys.path.insert(0,str(a.root/'tools/GHOST'))
from ghost_backend.compressed.hmatrix import ClusterTree

def run(path):
    data=json.loads(path.read_text()); h=data['event']['compressed']; n=h['unknowns']//2
    t=np.linspace(0,2*np.pi,n,endpoint=False); r=1+.2*np.cos(5*t);xy=np.c_[r*np.cos(t),r*np.sin(t)]
    length=np.linalg.norm(np.roll(xy,-1,axis=0)-xy,axis=1); inflate=np.maximum(length,np.roll(length,1))
    tree=ClusterTree(np.tile(xy,(2,1)),np.tile(inflate,2),h['leaf']); far,near=tree.partition(h['eta'])
    def get_shapes(lists):
        rows=[]
        for node,partners in lists.items():
            m=tree.size(node); w=sum(tree.size(ix) for ix in partners)
            rows.append([m,w,len(partners)])
        return np.array(rows)
    fs=get_shapes(far); ns=get_shapes(near)
    # columns and offsets are the ancillary arrays included in BlockRow.nbytes
    def aux(s): return int(np.sum(8*(s[:,1]+s[:,2]+1)))
    near_coeff=int(np.sum(ns[:,0]*ns[:,1])); near_bytes=16*near_coeff+aux(ns)
    assert len(fs)==h['interaction_lists'] and len(ns)==h['near_rows']
    assert h['dense_interaction_lists']==0 and near_coeff==h['near_coefficients'] and near_bytes==h['near_bytes'],(path.name,len(fs),near_coeff,near_bytes)
    assert np.min(fs[:,:2])>=256
    far_payload=h['far_bytes']-aux(fs); weights=16*fs[:,:2].sum(axis=1)
    # For the low-rank (<48) group, per-list payload <= 47 * 16 * (m+w).
    # Including *every* list in that upper bound overstates low-rank bytes,
    # so subtracting it from actual far payload gives a valid lower bound.
    upper_low_bytes=47*int(weights.sum()); basic_min=max(0,far_payload-upper_low_bytes)
    # Tighten without identifying any individual rank. For any rank 48 or above
    # on list i, rank<= min(m,w,max_rank). An excess above 47 requires us to
    # remove the corresponding list's 47-rank allowance from upper_low_bytes.
    # For all high lists, (r-47)/r <= (rank_max-47)/rank_max. Hence the excess
    # is <= total high-list factor bytes times this ratio (low ranks only shrink it).
    improved_min=int(np.ceil(basic_min*h['max_rank']/(h['max_rank']-47)))
    return dict(source=path.name,unknowns=int(2*n),lists=len(fs),rank_max=h['max_rank'],rank_mean=h['mean_rank'],min_axes=int(fs[:,:2].min()),max_axes=fs[:,:2].max(axis=0).tolist(),forward_bytes=h['retained_bytes'],far_bytes=h['far_bytes'],near_bytes=near_bytes,far_payload_bytes=far_payload,near_coefficients=near_coeff,upper_low_factor_bytes=upper_low_bytes,high_rank_payload_min_bytes=improved_min,high_rank_payload_min_share_forward=improved_min/h['retained_bytes'],high_rank_payload_min_share_far=improved_min/h['far_bytes'],max_inverse_rank=data['event']['preconditioners'][0]['max_rank'],inverse_bytes=data['event']['preconditioners'][0]['bytes'])

out={p.name:run(p) for p in a.records};a.out.write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2))
