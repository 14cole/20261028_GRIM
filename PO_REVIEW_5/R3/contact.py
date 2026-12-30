"""Touching lips, a small supported separation and a disjoint control.
All model dimensions in mm except cutoff offset in micrometers.
"""
from testbed import *
from probe import checked
from contextlib import nullcontext

# left and right lengths, width, shoulder height, lip thickness, gap, GHz, elevation, diagonal choice
SHAPES={
 'pilot':(200,170,110,60,1.,0.,3.4,40.,False),
 'plain':(135,183,121,53,53.,0.,2.8,37.,True),
 'thin':(205,140,129,45,.65,0.,4.,19.,True),
 'near':(175,182,83,57,1.05,.08,6.3,54.,False),
 'apart':(175,182,83,57,1.05,.8,6.3,54.,False),
 'short':(220,119,145,62,.35,0.,8.8,29.,True),
 'between':(200,170,110,60,.6,0.,3.4,40.,False)
}
def inputs():
    for name,(a,b,w,h,lip,gap,f,el,flip) in SHAPES.items():
        cutoff=100*m.rungs_of([m.C0/(f*1.e9)])[0].max()
        choices={'pilot':[8.835],'between':[7.5]}.get(name,[cutoff+um*.001 for um in (-100,-2,2)])
        for d in choices:
            t=np.concatenate((checks.box([-a-gap,0,h-lip],[-gap,w,h],flip),
                              checks.box([0,0,0],[b,w,h+d],not flip if name not in ('pilot','between') else False)))*.001
            label=name+'_'+str(round(1000*(d-cutoff)))
            yield label,t,f,el,cutoff,d,gap,lip,h,w
def probe(method):
    with (OUT/(method+'_contact.csv')).open('w') as fp:
        wr=csv.writer(fp,lineterminator='\n')
        wr.writerow('case GHz cutoff_mm step_mm lip_mm gap_mm play_mm expected_contact covered_at_cutoff foot_mm hit target_batch_foot_mm'.split())
        for name,t,f,el,cut,d,gap,lip,h,w in inputs():
            shape=m.MeshShape(m.to_axis_frame(t))
            assert not shape.open_part_count and shape.part_count==2
            j=m.MeshBody(shape,bounces=1)._joints
            # Midpoint of the top leading edge of the right prism, in the solver frame.
            points=np.array([[[h+d,0.,.5*w]]])*.001
            into=np.array([[[-1.,0.,0.],[0.,1.,0.]]])
            normals=np.array([[[0.,-1.,0.],[1.,0.,0.]]])
            part=np.array([shape.part[-1]])
            at=j._covered(points[:,0]+into[:,0]*cut*.001,into[:,0],normals[:,0],np.zeros(1),part)[0][0]
            # Repeat with and without a longer wavelength in the same physical mesh.
            def foot(maximum):
                a=j._feet(points,into,normals,np.zeros((1,2)),part,maximum)[0]
                return a[0,0,0]*1000
            r=.1*m.rungs_of([m.C0/(f*1.e9)])[0].max()
            a=foot(r)
            b=foot(.1*m.rungs_of([m.C0/1.e9])[0].max())
            exact=(gap<=j.play*1000 and d<=cut)
            assert at==(exact and cut<=d+lip)
            hit=a<=r*1000
            assert hit==(b<=r*1000)
            wr.writerow([name,f,cut,d,lip,gap,1000*j.play,exact,at,a,hit,b])
            print(method,name,exact,at,a,b,flush=True)
def field_jobs():
    for name,t,f,el,cut,d,gap,lip,h,w in inputs():
        if name.startswith(('pilot','between')):continue
        yield name,t,f,el,np.arange(0.,360.,5.),[1.,1.35,f,9.2,10.],1
if __name__=='__main__':
    method=sys.argv[1]
    with (checked() if method=='trial' else nullcontext()):
        probe(method)
        tabulate(method+'_fresh',field_jobs())
