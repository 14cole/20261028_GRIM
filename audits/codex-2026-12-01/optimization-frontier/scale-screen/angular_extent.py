"""Screen first-batch RHS rank for a 20-foot nonsymmetric PEC cross-section. No solve."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import scipy.linalg as la

sys.path.insert(0,str(Path(sys.argv[1]).resolve()/"tools/GHOST"))
from ghost_backend.twod.assembly.kernels import incident_loads

# Distinct oriented sides; x spans exactly one when normalized.
vertices=np.array([[-.50,-.045],[-.465,.055],[-.08,.088],[.14,.034],[.32,.058],[.50,-.004],[.39,-.041],[-.18,-.070]])

def mesh_for(span,h):
    vertices_m=vertices * span
    chunks=[]
    for a,b in zip(vertices_m,np.roll(vertices_m,-1,axis=0)):
        segments=int(np.ceil(np.linalg.norm(b-a)/h))
        chunks.extend(a+(b-a)*np.arange(segments)[:,None]/segments)
    nodes=np.asarray(chunks)
    elements=[]
    for i,(a,b) in enumerate(zip(nodes,np.roll(nodes,-1,axis=0))):
        edge=b-a;length=np.linalg.norm(edge)
        elements.append(SimpleNamespace(node_ids=(i,(i+1)%len(nodes)),p0=a,p1=b,center=(a+b)/2,
                                        length=length,normal=np.array([edge[1],-edge[0]])/length))
    return SimpleNamespace(nodes=nodes,elements=elements)

def run():
    rows=[]
    for span,ghz in ((.3,2.),(6.096,2.),(6.096,5.),(6.096,15.)):
        wave=299792458./(ghz*1e9);mesh=mesh_for(span,wave/12)
        for sweep,n,arc in (("half",180,180),("full",180,360),("full",360,360)):
            start=-90 if sweep=="half" else 0
            angles=np.linspace(start,start+arc,n,endpoint=False)[:256]
            moments=incident_loads(mesh,2*np.pi/wave,angles)
            ranks=[]
            for matrix in moments:
                v=la.svdvals(matrix,check_finite=False)
                ranks.append(int(np.count_nonzero(v>1e-8*np.linalg.norm(v))))
            row=dict(span=span,ghz=ghz,requested=n,batch=len(angles),arc=arc,nodes=len(mesh.nodes),
                     rank_lower_bound_u_dn=ranks,first_batch_half_rank_cap=int(np.ceil(.5*len(angles)))-1)
            rows.append(row)
            print(row,flush=True)
    Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+"\n")

if __name__=="__main__":
    run()
