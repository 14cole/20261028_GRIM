"""One-look ray audit and a control that removes only unused heights."""
from slot import *
f=3.387
az=np.array([15.])
el=9.
d,b=radar_frame_basis(az,[el],90.)
body=m.MeshBody(m.MeshShape(m.to_axis_frame(slot())),bounces=1)
edges=body.edges_at([f,7.])

def mask(e):
    # Duplicate the angular acceptance and origin construction in MeshBody._some.
    up=e.faces[:,0]
    into=np.cross(up,e.along)
    across=np.mod(np.arctan2(d@up.T,d@into.T),2*np.pi)
    across=np.where(across>np.pi+.5*e.angle,across-2*np.pi,across)
    above=np.stack([across,e.angle-across])
    counted=np.clip(.5+.5*above/e.doubt.T[:,None],0.,1.).prod(axis=0)
    rows,columns=np.nonzero((counted>0)&~e.free)
    side=np.argmin(above[:,rows,columns],axis=0)
    near,face=above[side,rows,columns],e.faces[columns,side]
    start=e.seen_from[columns]+e.clear[columns,side,None]*face
    toward=d[rows]+np.maximum(2*m._ALONG_A_FACE-near,0.)[:,None]*face
    hit=[body._occluder._rays_clear(start+1.01*h*face,toward,body._occluder.bias,None)
         for h in np.r_[0,e.low.height]]
    orig,lo,hi=hit
    weight=e.share[columns]@e.rungs[:,0]
    lost=(~orig)&lo&(~hi)&(weight>0)
    point=e.middle[columns[lost]][:,[1,2,0]]*1000
    with (OUT/'rays.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('id x_mm y_mm z_mm length_mm share base_clear lower_clear upper_clear'.split())
        for i,j in enumerate(np.flatnonzero(lost)):
            writer.writerow([columns[j],*point[i],e.length[columns[j]]*1000,weight[j],orig[j],lo[j],hi[j]])
    assert lost.any() and not (e.low.share[0]@e.rungs[:,0])
    print('Affected rays',sum(lost),'weighted length mm',(weight[lost]@e.length[columns[lost]])*1000,
          'range',point.min(0),point.max(0))

def one(e):
    q=body.fields(d,[f],workers=1,edges=e)
    scatter=q[:,:,[0,2,2,1]].reshape(1,1,2,2)
    return np.einsum('nai,nfab,nbi->nfi',b,scatter,b)[0,0]
mask(edges)
a=one(body.edges_at([f]))
group=edges._replace(rungs=edges.rungs[:,:1])
g=one(group)
indices=(edges.low.share@edges.rungs[:,0])>0
reduced=group._replace(low=edges.low._replace(height=edges.low.height[indices],share=edges.low.share[indices]))
z=one(reduced)
with independent():
    c=one(group)
np.testing.assert_allclose(np.stack([z,c]),np.stack([a,a]),atol=1e-12,rtol=0)
assert abs(db(g)[0]-db(a)[0])>3.
with (OUT/'isolation.csv').open('w') as fp:
    writer=csv.writer(fp,lineterminator='\n')
    writer.writerow('case pol real_m imag_m dBsm delta_dB'.split())
    for label,field in [('alone',a),('grouped',g),('remove_unused',z),('independent',c)]:
        for j,pol in enumerate(['VV','HH']):
            writer.writerow([label,pol,field[j].real,field[j].imag,db(field)[j],db(field)[j]-db(a)[j]])
print('levels',db(a),db(g),db(z),db(c))
