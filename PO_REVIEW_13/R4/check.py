"""Verify the three-cell junction and compare with the same underlying wall."""
from root import HERE,model,physical,stream,mesh,whole
import numpy as np
import pandas as pd
import sys
R12=HERE.parents[1]/'PO_REVIEW_12'
sys.path.insert(0,str(R12/'R2'))
import analyze as a

def trace(m,ids,v):
    wall,idx,q,j,touch,meta=m
    n,span=meta['n'],meta['span_cells']
    f=meta['fin_panels_per_arm']
    width=meta.get('thickness_cells',1)
    np.testing.assert_array_equal(ids,v['root_ids'])
    # Extract from the fin side, independent of the order of the wall patches.
    ends=np.r_[0:n,n*span:n*span+n,2*n*span:2*n*span+width,
           2*n*span+span*width:2*n*span+(span+1)*width]
    im=j[ends,0]
    assert min(im)>0
    np.testing.assert_array_equal(np.sort(im-1),ids)
    order=np.searchsorted(ids,im-1)
    points=q[ends][:,[0,3]]
    length=np.linalg.norm(points[:,0]-points[:,1],axis=1)
    roots=np.fft.ifft(v['roots'][:,order,:],axis=0)
    return points,roots,length

def geometric_check(m,ids):
    wall,idx,q,j,touch,meta=m
    n,s=meta['n'],meta['span_cells']
    old=stream.make(n,s,meta['target_n'],meta['compact'])
    np.testing.assert_array_equal(wall,old[0])
    np.testing.assert_array_equal(idx,old[1])
    end=2*n*s
    np.testing.assert_array_equal(q[:end],old[2][:end])
    f=meta['fin_panels_per_arm']
    def at(y,u,v):
        return (1-u)*(1-v)*y[0]+u*(1-v)*y[1]+u*v*y[2]+(1-u)*v*y[3]
    for r,face in enumerate(old[2][end:old[-1]['fin_panels_per_arm']]):
        for t in range(3):
            z=q[end+3*r+t]
            for u,v in [(0,0),(1,0),(1,1),(0,1),(.23,.71)]:
                want=at(face,u,(v+t)/3) if r<2*s else at(face,(u+t)/3,v)
                assert np.max(abs(at(z,u,v)-want))<2.e-15
    def area(y):
        a,b,c,d=y
        return np.cross(c-a,d-b)*.5
    for r,b in enumerate([meta['lo'],meta['hi']-1]):
        p=wall[0,b];u=area(p);v=q[f+4*r:f+4*r+4]
        assert np.max(abs((v-p[0])@u))<2.e-14*np.linalg.norm(u)
        np.testing.assert_allclose(sum(np.linalg.norm(area(y)) for y in v),np.linalg.norm(u),rtol=1.e-12)
        for y in v:
            cross=np.cross(np.roll(y,-1,axis=0)-y,np.roll(y,1,axis=0)-y)@area(y)
            assert min(cross)>0
    return physical(m,ids)[-1]

def verify(compact):
    path=HERE/('compact.npz' if compact else 'T3.npz')
    z=a.field(path,False)
    m,ids=model(compact)
    nv=geometric_check(m,ids)
    assert z['vertices']==nv
    for k,v in m[-1].items():np.testing.assert_allclose(z[k],v,rtol=1.e-13)
    np.testing.assert_array_equal(z['rule'],[2,4,6])
    assert z['drive_order']==4
    np.testing.assert_array_equal(np.sort(z['ranks'][:,0]),np.arange(96))
    assert z['ranks'][:,2].max()<5.e-10 and z['diag'][:,1].max()<1.e-7 and z['symmetry'].max()<1.e-7
    assert z['disk_bytes']==16*(49*(2*z['intervals']-1)**2+96*abs(m[3]).max()*(2*z['intervals']-1))
    for k in range(4):
        np.testing.assert_allclose(z['sector'][k].reshape(18,3,2),
            z['arm_terms'][k]+z['wall_terms'][(-k)%4::4].sum(0),atol=1.e-11)
    trace(m,ids,z)
    if compact:
        root=z['physical_roots']
        err=whole.relative(root[:,:,:108],z['roots'])
        assert whole.relative(z['amp'],z['direct'])<1.e-8 and err<1.e-8
        print('Compact relative root discrepancy',err)
    return z,m,ids

def roots(b,z,m,ids):
    o=stream.make(32,16,56)
    p,y,ell=trace(o,b['root_ids'],b)
    q,x,ds=trace(m,ids,z)
    np.testing.assert_array_equal(p[:64],q[:64])
    np.testing.assert_allclose(p[-2:],q[64:].reshape(2,3,2,3)[:,[0,2],[0,1]],atol=2.e-15)
    np.testing.assert_allclose(ds[64:].reshape(2,3).sum(1),ell[-2:],atol=2.e-15)
    u=np.concatenate([x[:,:64],x[:,64:].reshape(4,2,3,108).sum(2)],axis=1)
    v=np.concatenate([y[:,:64],np.repeat(y[:,64:]/3,3,axis=1)],axis=1)
    def metric(cur,ref,weights):
        norm=lambda f:np.sqrt((abs(f)**2/weights[None,:,None]).sum((0,1)))
        return np.tile(norm(cur-ref)/norm(ref),4)
    return dict(common_flux_rel=metric(u,y,np.ones(66)),sides_rel=metric(u[:,:64],y[:,:64],ell[:64]),
        ends_rel=metric(u[:,64:],y[:,64:],ell[64:]),resolved_trace_rel=metric(x,v,ds))

def run(draw):
    c=verify(True)[0]
    z,m,ids=verify(False)
    b=a.load(56,False)
    np.testing.assert_array_equal(z['bare'],b['bare'])
    d=pd.DataFrame(dict(az_deg=a.flat(a.CUT[0]),el_deg=a.flat(a.CUT[1]),pol=a.flat(a.CUT[2]),**roots(b,z,m,ids)))
    r=pd.read_csv(R12/'R8/controls.csv')
    chord=a.field(HERE.parent/'R3/chord40.npz',False)
    out=[]
    for k,title in [('amp','Whole vehicle'),('bare','Bare hull'),('increment','Fin increment')]:
        v=a.table(['T3','F871'],[z,b],k)
        np.testing.assert_array_equal(v.az_deg,r.az_deg)
        np.testing.assert_array_equal(v.el_deg,r.el_deg)
        np.testing.assert_array_equal(v.pol,r.pol)
        prior=r[[f'{t}_{k}_dBsm' for t in ['F641','F756','F871','A905','H871','S24']]].to_numpy().T
        v['six_range_dB']=np.ptp(prior,axis=0)
        v['with_T3_dB']=np.ptp(np.vstack([prior,v.T3_dBsm]),axis=0)
        v['eight_range_dB']=np.ptp(np.vstack([prior,v.T3_dBsm,a.db(chord[k]).ravel()]),axis=0)
        v['region']=np.where(v.el_deg==0,'broadside','oblique')
        v['miss']=abs(v.T3_dB)>3
        v['half']=abs(v.T3_dB)>.5
        d[k+'_range_dB']=v.eight_range_dB
        d[k+'_rel']=np.maximum.reduce([r[k+'_relative'].to_numpy(),abs(z[k]/b[k]-1).ravel(),abs(chord[k]/b[k]-1).ravel()])
        out.append(v)
        if draw:a.plot(HERE/(k+'.png'),['T3','F871'],[z,b],k,title)
    d['total']=d.amp_range_dB<=.5
    d['joint']=d.filter(regex='_range_dB$').max(axis=1)<=.5
    d['complex']=d[['amp_rel','bare_rel','increment_rel']].max(axis=1)<=1-10**(-.5/20)
    d['both']=d.joint&d.complex
    v=pd.concat(out,ignore_index=True)
    def summary(by):
        return v.groupby(by).agg(n=('az_deg','size'),over3=('miss','sum'),over_half=('half','sum'),
            median_dB=('T3_dB',lambda t:t.abs().median()),max_dB=('T3_dB',lambda t:t.abs().max()),
            max_deg=('T3_phase_deg',lambda t:t.abs().max()),six=('six_range_dB',lambda t:(t<=.5).sum()),
            eight=('eight_range_dB',lambda t:(t<=.5).sum())).reset_index()
    timing=[]
    for tag,u in [('compact',c),('F871',b),('T3',z)]:
        timing.append(dict(grid=tag,**{k:u[k].item() for k in ['cpu_s','wall_s','peak_MiB','disk_bytes','unknowns','panels','root_edges']},
            cond=u['diag'][:,0].max(),residual=u['diag'][:,1].max(),probe=u['ranks'][:,2].max()))
    small=a.table(['sector','direct'],[dict(amp=c['amp']),dict(amp=c['direct'])],'amp')
    if draw:a.plot(HERE/'compact.png',['sector','direct'],[dict(amp=c['amp']),dict(amp=c['direct'])],'amp','Compact')
    for fn,t in [('levels.csv.gz',v),('summary.csv',summary(['field','region'])),
             ('depth.csv',summary(['field','depth_bin'])),('cuts.csv',summary(['field','el_deg','pol'])),
             ('roots.csv',d),('timing.csv',pd.DataFrame(timing)),('compact.csv',small)]:
        a.saved(HERE,fn,t,draw)
    print('Verified thickness, transitions, direct currents, 1,296 full-size and 432 compact comparisons.')
if __name__=='__main__':run('generate' in sys.argv[1:])
