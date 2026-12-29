from datasets import *
d=make()
c,b=make(),make()
archive('mbox',d/'test.grim')
command('convert',d,c,'.csv')
command('convert',c,b,'.grim')
with np.load(d/'test.grim') as origin,np.load(b/'test.grim') as returned:
    z=origin['rcs_complex']
    v=returned['rcs_complex']
    print(origin['storage_domain'],returned['storage_domain'])
    print('max physical amplitude change',np.max(abs(z/(2*np.sqrt(k))-v)))
    print('max phase difference rad',np.max(abs(np.angle(z/v))))
