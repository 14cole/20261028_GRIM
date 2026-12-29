from certificate import *
def ogive(long=False):
    for unit in (['meters','inches'] if long else ['meters']):
        g=geo([bulk(meridian('ogive'))],0,{1:'1.001 0 1 0'},scale=1 if unit=='meters' else 1/.0254)
        r=run(f'ogive_{unit}',g,check,[60.],workers=1,units=unit)
        m=r['metadata']
        print('certified',m['mesh_convergence_certified'],m['warnings'])
        for pol,gate in m['mesh_convergence']['polarizations'].items():
            print(pol,'2-mesh difference',gate['complex_max_normalized'],'estimated',gate['estimated_published_complex_max_normalized'])
    for h in ([.005,.00325,.0025,.002] if long else [.00325]):
        for p in ('HH','VV'):
            amp,cross,count,res=solve('ogive',.001,h,60,p)
            got=field(r,p)[0]
            print(p,'certified',got,db(got),'DDA',h,amp,db(amp),'cross',cross,'local',abs(got/amp-1),'peak (Born)',abs(got-amp)/abs(b3('ogive',90)*.001))
    for n in ([-80,-200,-400] if long else [-200]):
        f=run(f'ogref{n}',body('ogive',.001,n),bor,[60.],workers=1)
        for p in ('HH','VV'):
            print(n,p,field(f,p)[0],db(field(f,p)[0]))
if __name__=='__main__': ogive('extended' in sys.argv)
