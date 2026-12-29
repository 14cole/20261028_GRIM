from metrics import *
p=meridian('flat')
for n in (0,-80):
    r=run(f'shellcore{n}',geo([bulk(p),(5,0,1,2,p*[.6,.8])],n,{1:'1.01 0 1 0',2:'1 0 1 0'}),bor,[45.,90.],workers=1)
    for pol in ('HH','VV'):
        if r: print(pol,field(r,pol))
