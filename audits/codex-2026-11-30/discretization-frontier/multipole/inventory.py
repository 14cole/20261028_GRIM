"""Measure immediate fixture coverage of the two intentionally narrow readers."""
from pathlib import Path
import argparse,sys,json,hashlib
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args()
repo=a.repo.resolve();root=Path(__file__).resolve().parent
sys.path.insert(0,str(repo/'tools/GHOST'));sys.path.insert(0,str(root/'local'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from modes import recognize
from shapes import decompose
inputs=[repo/'airfoil.geo']+sorted(q for q in (repo/'tools/GHOST').rglob('*') if q.is_file() and q.suffix.lower()=='.geo')
out=[]
for path in inputs:
    row=dict(file=path.relative_to(repo).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    try: snap,base=load_geometry_snapshot(str(path),{})
    except Exception as e:row['parse_error']=repr(e);out.append(row);continue
    if path==repo/'airfoil.geo':
        import numpy as np
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        from scipy.spatial import cKDTree
        pts=np.array([pt for seg in snap['segments'] for q in seg['point_pairs'] for pt in ((q['x1'],q['y1']),(q['x2'],q['y2']))])
        graph_counts={}
        for tol in (0,1e-8,1e-6):
            pairs=cKDTree(pts).query_pairs(tol*np.ptp(pts,axis=0).max(),output_type='ndarray')
            edges=np.vstack([np.arange(len(pts)).reshape(-1,2),pairs])
            matrix=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(pts),len(pts)))
            graph_counts[str(tol)]=int(connected_components(matrix,directed=False,return_labels=False))
        row['endpoint_connected_components_by_relative_tolerance']=graph_counts
    try:
        circles=recognize(snap)
        if not circles:raise ValueError('empty')
        row['analytic_circles']=len(circles)
    except (ValueError,KeyError,TypeError,IndexError) as e:row['circle_refusal']=str(e)
    try:
        bodies=decompose(snap)
        if not bodies:raise ValueError('empty')
        row['literal_components']=len(bodies);row['exact_centered_shapes']=len(set(b[2] for b in bodies))
    except (ValueError,KeyError,TypeError,IndexError) as e:row['decomposition_refusal']=str(e)
    out.append(row)
print(json.dumps(out,indent=2))
