"""Frozen diagnostic changes to isolated functions, in memory only."""
from pathlib import Path
import csv,inspect,time,textwrap,sys,resource
import numpy as np
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R11=HERE.parents[1]/'PO_REVIEW_2/R11'
sys.path.insert(0,str(R11))
from shapes import m, rb, fixture

def amended(target,needle,replace):
    source=textwrap.dedent(inspect.getsource(target))
    assert source.count(needle)==1
    env=dict(target.__globals__)
    exec(compile(source.replace(needle,replace),'<review>', 'exec'),env)
    return env[target.__name__]

# Keep the original axis candidates. For each one rank only cuts that
# do not exceed its median maximum radius by the existing outline allowance.
consensus=amended(rb.find_round_body,
    '        for lines, flat in cuts(axis, foot):',
    '''        views=list(cuts(axis,foot))
        if not views:continue
        maxima=np.array([lines[0][0][:,0].max() for lines,flat in views])
        cap=np.median(maxima)+_ON_THE_BODY
        for (lines,flat),peak in zip(views,maxima):
            if peak>cap:continue''')
# A planar interior subdivision can make a skinny triangle. Require two
# mutually supportive incident faces before protecting its source normal.
protected=amended(m.MeshShape._straighten,
    '    length = np.tile(length, 2)',
    '''    agree=np.einsum('ij,ij->i',self.normals[mine],self.normals[theirs])>=np.cos(np.deg2rad(1.))
    open_ &= np.bincount(mine[agree],minlength=len(open_))<2
    length = np.tile(length, 2)''')

def generate(i):
    t,tips,rot,shift,meta=fixture(i)
    def world(a):
        x=a@rot.T+shift
        if meta['binary32']:x=x.astype('f4').astype(float)
        return m.to_axis_frame(x)
    return world(t),world(tips),meta

def observation(i,trial):
    t,tips,meta=generate(i)
    t0=time.perf_counter()
    with patch.object(m.MeshShape,'_straighten',protected if trial else m.MeshShape._straighten):
        shape=m.MeshShape(t)
    edge_s=time.perf_counter()-t0
    def dist(edges):
        return np.max(abs(edges[None]-tips[:,None]),axis=(2,3))
    miss=np.minimum(dist(shape.edges),dist(shape.edges[:,::-1])).min(axis=1)>1e-6*meta['length_m']
    t0=time.perf_counter()
    result=(consensus if trial else rb.find_round_body)(shape.triangles,shape.skin)
    search_s=time.perf_counter()-t0
    ref=meta['radius_m']
    rad=result.outline[:,0].max() if result else np.nan
    return dict(case=i,trial=int(trial),family=meta['family'],solids=meta['solids'],faces=len(t),
              true_mm=ref*1000,max_mm=rad*1000,error_pct=100*(rad/ref-1),n=len(tips),missing=miss.sum(),
              all_raw=len(shape.edges),edge_s=edge_s,search_s=search_s,
              process_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)

if __name__=='__main__':
    # Case 52 and 39 motivated the two tests. Include every old radius or tip failure
    # plus every twentieth old control and 120 unused consecutive seed indices.
    known={39,787,851}
    with (R11/'dispatch.csv').open() as f:
        known.update(int(row['case']) for row in csv.DictReader(f))
    ordered=[52,39]+sorted(known-{52,39})+sorted(set(range(0,1000,20))-known)+list(range(1000,1120))
    with (HERE/'geometry.csv').open('w') as file:
        for j,i in enumerate(ordered):
            for trial in [False,True]:
                row=observation(i,trial)
                row['group']='held_out' if i>=1000 else ('known' if i in known else 'prior_control')
                if not j and not trial:
                    w=csv.DictWriter(file,fieldnames=list(row),lineterminator='\n')
                    w.writeheader()
                w.writerow(row)
                if abs(row['error_pct'])>1 or row['missing'] or j<2:print(i,trial,row['error_pct'],row['missing'],flush=True)
            file.flush()
