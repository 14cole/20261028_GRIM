"""Matched 28 kHz step on the connected conductor and nominal external controls."""
from fields import *
def compact():
    z=archive(HERE,'compact')
    assert z['dense_edges']==z['unknowns']==1152 and z['dense_panels']==z['panels']==624
    direct=z['direct'];t=z['dense_interior']
    assert t.shape==(5,4,36,108)
    err=[whole.relative(z['amp'][:,:18].reshape(direct.shape),direct),
         whole.relative(z['roots'],-t[:,:,-6:]),
         whole.relative(z['surface'].reshape(5,-1)**2*1152,z['dense_energy'])]
    for k,s in [('inner',slice(0,24)),('held',slice(24,30))]:
        err.append(whole.relative(z[k].reshape(5,-1),np.sqrt(np.mean(abs(t[:,:,s])**2,axis=(1,2)))))
    assert max(err)<2.e-7,err
    print('Compact tall QR relative differences (return, roots, energy, fitted, held)',np.array(err))
def main(make):
    compact()
    tests=[];costs=[];records=[]
    old=np.load(HERE/'benchmark.npz')
    assert np.isclose(old['GHz'],10.000028,rtol=0.,atol=1.e-12)
    center=audit(HERE,'center',tests,costs)
    offset=audit(HERE,'offset',tests,costs,old)
    np.testing.assert_array_equal(center['loc'],offset['loc'])
    np.testing.assert_array_equal(center['root_ids'],offset['root_ids'])
    np.testing.assert_array_equal(center['rule'],[3,4,6])
    for j,(z,name) in enumerate(zip([center,offset],['center','offset'])):
        wall=np.load([R12/'R9/346.npz',R13/'R9/wall.npz'][j])['bare']
        costs[j]['wall_replay_m']=np.max(abs(tile(z['bare'])-wall))
        assert costs[j]['wall_replay_m']<2.e-9
        # The old solve on the offset reuses the assembled blocks. Report
        # assembly once per end-to-end run, with the peak over both steps.
        if j:
            for key,col in [('cpu_s',0),('wall_s',1)]:costs[j]['plain_'+key]+=z['build'][col]
            costs[j]['plain_MiB']=max(costs[j]['plain_MiB'],z['build'][2])
    c=center['amp'];o=offset['amp']
    f,s,spread=control()
    h=np.load(R12/'R6/order.npz')['amp']
    for i,t in enumerate(tags):
        pair(records,'step',t,c[i],o[i],spread,db(o[0])-db(c[0]))
        for name,v in [('center',c),('offset',o)]:
            pair(records,name,t,v[0],v[i],spread,np.zeros(shape))
        for label,ref in [('F871',f),('S24',s),('H871',h)]:
            pair(records,label,t,ref,c[i],spread,db(c[0])-db(ref))
    d=tables(HERE,records,tests,costs,make)
    # Relative complex changes in root current over the two frequencies.
    rr=[]
    def norm(u):return np.linalg.norm(u,axis=(0,1))
    for i,t in enumerate(tags):
        r=rows();r['method']=t
        a,b=center['roots'][i],offset['roots'][i]
        r['root_step_rel']=tile(norm(b-a)/norm(a)).ravel()
        r['root_center']=tile(norm(a)).ravel()
        r['root_offset']=tile(norm(b)).ravel()
        rr.append(r)
    save(HERE,'roots.csv.gz',pd.concat(rr,ignore_index=True),make)
    if make:
        plot(HERE,'step','step',d,[('Plain','plain'),('Weight 1','w1')],
             'Frequency step on drawing A  ·  dashed lines at 10.000028 GHz',paired=True)
        for name,freq in [('center','10'),('offset','10.000028')]:
            plot(HERE,name,name,d,[('Weight 0.1','w0.1'),('Weight 1','w1'),('Weight 10','w10'),('96 points','half')],
                 'Interior equations on drawing A  ·  '+freq+' GHz  ·  differences from the plain solution')
        for label in ['F871','S24','H871']:
            plot(HERE,label,label,d,[('Q346','plain'),('Q346 weight 1','w1')],
                 'Drawing A at 10 GHz  ·  differences from '+label)
    print('Connected Q346 verified',len(d),'rows')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
