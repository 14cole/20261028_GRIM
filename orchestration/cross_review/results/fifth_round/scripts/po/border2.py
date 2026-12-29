import sys
src=open('border.py').read().split("for thick,n,g,z in")[0]; exec(src)
ang=np.array([0,3.,6,10,15,20,30,40])
print('front rounding its own block, the same impedance everywhere; less exact; angle',row(ang))
for thick,g,z in ((.25,3.,300+0j),(.25,3.,100+0j),(.25,1.5,100+0j)):
    r=thick/2; ex=geo(plate2(8,thick,24),g,ang,z)
    for n in (3,4,6,8,12,24):
        t=extruded(plate2(8,thick,n),2.); m=t.mean(1)/INCH; out=[]
        for name,s in (('one block',np.ones(len(t),int)),('own block',np.where(m[:,0]>4-r,2,1))):
            many=s.max(); Z=np.full((many,1),z/376.73) if many>1 else np.array([z/376.73]); b,a=(db(field(MeshBody(MeshShape(t,skin=s),bounces=1),looks2(ang),g,q,impedance=Z)[:,0,:2],2.)-ex for q in (True,False)); out.append(f'{name} new HH {drow(b[:,1])} VV {drow(b[:,0])}')
            if name=='own block': out.append(f'old HH {drow(a[:4,1])}')
        print(f'{thick} in thick, r {r*g/11.80285:.3f} wl, {z.real:g} ohm {n:2d} steps: '+' | '.join(out),flush=True)
