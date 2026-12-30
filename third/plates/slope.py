"""Unadjusted axial response and contrast scaling, not an accepted result."""
import numpy as np

from score import db,root,wave,ft
def main():
    records=[]
    for name in ('weak','half','null'):
        p=root/'axial'/(name+'_meters')
        q=np.load(p/'estimate.npz')
        z=q['vals'].mean();ref=q['ref'].item()
        values=[]
        for i in range(4):
            raw=[np.load(p/f'{i}_{int(has)}.npz')['z'] for has in (True,False)]
            values.append(raw[0]-raw[1])
        values=np.array(values)
        assert np.array_equal(q['d'],values)
        a=np.mean([ft.endless_skin(values[:,i],q['r'],2*np.pi/wave,[0.],q['adm'][i])[0] for i in range(2)])
        assert abs(a-z)<1.e-17
        print(name,'extracted',z,'derivative',ref,'RCS dBsm',db(z*np.sqrt(4*np.pi)))
        records.append((z,ref))
    (w,r),(h,s),(n,_)=records
    assert abs(r-2*s)<1.e-18
    relative=abs((w-2*h)/w)
    print('direct relative contrast scaling',relative, 'pass',relative<=.01)
    print('input-equivalent bias from two contrasts',2*h-w,'vs equal materials',n)
    print('nominal largest one-plate complex difference of zero-contrast fields (m)',max(abs(np.load(root/'axial/null_meters/estimate.npz')['d'][:,0,0])))
    print('fit from slope using the two nonzero contrasts',2*(w-h),'ratio',2*(w-h)/r,'nominal dB difference',db(2*(w-h)/r))
    print('slope after subtracting null, relative scaling',abs((w-2*h+n)/(w-n)))
    print('Only direct scaling <=1% supports interpreting a derivative as the finite-case reference.')


def quarter():
    positive=('weak','half','quarter')
    def read(name,key):return np.load(root/'axial'/(name+'_meters')/'estimate.npz')[key]
    def plain(name):
        return np.array([np.load(root/'axial'/(name+'_meters')/f'{i}_0.npz')['z'] for i in range(4)])
    w,h,q=[read(name,'vals').mean() for name in positive]
    same=max(np.max(abs(plain(k)-plain('weak'))) for k in positive[1:])
    print('Max repeated plain plate field change (m)',same)
    a=2*(w-h)
    b=4*(h-q)
    ref=read('weak','ref').item()
    assert abs(read('quarter','ref')-ref/4)<1.e-18
    print('Quarter response (m)',q,'dBsm',db(np.sqrt(4*np.pi)*q))
    print('Direct half/quarter relative error',abs(h-2*q)/abs(h))
    for source,v in [('first',a),('second',b)]:
        print(source,'slope on 0.003 scale',v,'target',ref,'dB',db(v/ref),'mag pct',100*abs(abs(v/ref)-1),'complex pct',100*abs(v/ref-1),'phase',np.angle(v/ref,deg=True))
    print('Complex slope spread',abs((a-b)/a),'pass',abs((a-b)/a)<=.01)
if __name__=="__main__":
    main()
    quarter()
