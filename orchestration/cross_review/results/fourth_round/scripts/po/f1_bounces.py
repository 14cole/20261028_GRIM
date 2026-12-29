from lib import *
a=lambda *v:[tuple(p) for p in arc(*v)]; nose=ogive(4,20,40); h=.0625; R2=4+h; r=.015; asp=np.array([0.,2,5,10,15,20,25,30]); L=looks3(asp)
line=nose+[(4,-30)]+a(R2-r,-30-r,r,90,-90,6)+[(R2,-48),(0,-48)]; t=turned(line,48)
ex=exact3(line,1.5,asp)
for b in (1,None):
    body=MeshBody(MeshShape(t),bounces=b)
    for lab,rr in (('old',False),('new',True)):
        v=db(field(body,L,1.5,rr)[:,0,:2]); print('bounces',b,lab,'less exact, HH',(v-ex)[:,1].round(1),'VV',(v-ex)[:,0].round(1),flush=True)
