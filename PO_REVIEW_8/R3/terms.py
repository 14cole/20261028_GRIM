"""Observe the PO sum. Keep its own shadow, phase, edge and stopping decisions."""
from pathlib import Path
import sys,time,resource,textwrap,inspect
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'PO_REVIEW_6/R7'))
import po
from ghost_backend.assembly.fields import radar_frame_basis
m=po.tab.m

def observer(cls,method):
    src=textwrap.dedent(inspect.getsource(getattr(cls,method)))
    env=vars(m).copy()
    if method=='__init__':
        a='    self._skin = shape.skin[owner]'
        b=a+'\n    self.face_owner = owner'
    else:
        a='        for column, wavenumber in enumerate(k):'
        b='''        choose = fin[self.face_owner[pieces]]
        surface = scale * _phase_sums(path.T, k, (weight*choose)[:,None], cancel_check)
        inside = (faced[row]>0) & (~lit[row]) & (~fin[self.face_owner])
        shadow = -scale * _phase_sums(2*(self._corners[inside]@look).T, k,
                       faced[row,inside,None], cancel_check) if inside.any() else np.zeros(len(k),complex)
        pieces_out = np.zeros((5,len(k),3),complex)
        surface_all = field[row].copy()
        for column, wavenumber in enumerate(k):'''
        a2='            field[row, column] += strength[:, some] @ phase / (2.0 * math.pi)'
        b2=a2+'''
            group=labels[seen[some]]
            for label in range(5):
                take=group==label
                pieces_out[label,column]=strength[:,some][:,take]@phase[take]/(2*np.pi)
        collected.append((surface_all,surface,shadow,pieces_out,field[row].copy()))'''
        assert src.count(a2)==1
        src=src.replace(a2,b2)
        env.update(fin=fin,labels=labels,collected=collected)
    assert src.count(a)==1
    exec(src.replace(a,b),env)
    return env[method]

def solve():
    global fin,labels,collected
    start=time.process_time(),time.perf_counter()
    g=po.g
    t=g.exterior('full',3)
    fin=g._fins.copy()
    u,b=radar_frame_basis(g.AZ,g.EL,90.)
    np.testing.assert_allclose(u[1],m.to_axis_frame(np.array([1.,0,0])),atol=1e-12)
    freq=np.array([3.,5.,10.])
    from GRIM_Backend.geometry.surface import read_surface_blocks
    with po.tab.tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/"audit.stl"
        po.tab.stl(src,t)
        loaded=read_surface_blocks(str(src))[0]
    np.testing.assert_allclose(loaded,t,atol=2e-7)
    shape=m.MeshShape(m.to_axis_frame(loaded))
    assert len(t)==len(shape.triangles)
    with patch.object(m.MeshBody,'__init__',observer(m.MeshBody,'__init__')):
        body=m.MeshBody(shape)
    ed=body.edges_at(freq)
    # Label by incident faces and the exact midpoint line of a swept fin.
    adj=fin[ed.face].sum(1)
    labels=adj.copy()
    r=np.linalg.norm(ed.middle[:,1:],axis=1)
    rt=po.long.radius(.127)*np.cos(g.THETA)+.0762
    z=ed.middle[:,0]
    frac=np.clip((r-po.long.radius(.127))/(rt-po.long.radius(.127)),0,1)
    labels[(adj==2)&(z>.127-frac*(.127-.055033333333333))]=3
    labels[(adj==2)&(r>rt-.00001)]=4
    collected=[]
    with patch.object(m.MeshBody,'_some',observer(m.MeshBody,'_some')):
        raw=body.fields(u,freq,edges=ed,workers=1)
    assert len(collected)==len(u)
    def co(q):
        return np.einsum('nai,nfab,nbi->nfi',b,q[:,:,[0,2,2,1]].reshape(len(u),3,2,2),b).reshape(72,3,3,2)
    s,fs,shadow,parts,first=map(np.asarray,zip(*collected))
    np.testing.assert_allclose(s+parts.sum(1),first,rtol=0,atol=1e-11)
    vals=dict(total=co(raw),bounce=co(raw-first),facets=co(s),
              fin=np.repeat(fs.reshape(72,3,3,1),2,axis=-1),shadow=np.repeat(shadow.reshape(72,3,3,1),2,axis=-1))
    for i,name in enumerate(['skin_edge','root','aft','fore','tip']):vals[name]=co(parts[:,i])
    np.testing.assert_allclose(vals['total'],np.load(REPO/'PO_REVIEW_7/R5/po_3.npz')['amp'],atol=1e-8,rtol=1.e-7)
    print(np.bincount(labels),flush=True)
    np.savez_compressed(HERE/'terms.npz',**vals,counts=np.bincount(labels),cpu_s=time.process_time()-start[0],
             wall_s=time.perf_counter()-start[1],peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if __name__=='__main__':solve()
