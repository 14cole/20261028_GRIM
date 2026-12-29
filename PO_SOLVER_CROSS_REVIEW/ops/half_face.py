"""Closed solid plus a half-face shell. All parts are bare, geometry in meters."""
from workflow_cases import *
from collections import Counter

def box(p,count):
    xyz=np.array([(x,y,z) for z in (0,.125) for x,y in ((0,0),(.3,0),(.3,.2),(0,.2))])
    with netcdf_file(str(p),'w') as h:
        for dim,num in [('dim',3),('nodes',8),('blocks',1+bool(count)),('elements',1),('chars',32)]:
            h.createDimension(dim,num)
        c=h.createVariable('coord','d',('dim','nodes'))
        c[:]=xyz.T
        ids=h.createVariable('eb_prop1','i',('blocks',))
        ids[:]=np.arange(1,2+bool(count))
        names=h.createVariable('eb_names','c',('blocks','chars'))
        names[:]=np.array(['box','patch'][:1+bool(count)],'S32').view('S1').reshape(-1,32)
        vol=h.createVariable('connect1','i',('elements','nodes'))
        vol[:]=np.arange(1,9)[None,:]
        vol.elem_type='HEX8'
        if count:
            h.createDimension('patches',count)
            faces=h.createVariable('connect2','i',('patches','dim'))
            faces[:]=np.array([[5,6,7],[5,7,8]])[:count]
            faces.elem_type='TRISHELL3'

def check(d,i):
    mesh=d/f'box{i}.exo'
    box(mesh,i)
    triangles,idx,names=read_surface_blocks(str(mesh))
    area=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)/2
    pairs=Counter(tuple(sorted(map(tuple,(s,t)))) for f in triangles for s,t in zip(f,np.roll(f,1,axis=0)))
    cap=np.all(triangles[:,:,2]==.125,axis=1)
    print('patches',i,'facets',len(triangles),'area',area.sum(),'cap',area[cap].sum(),
          'unpaired edges',sum(n==1 for n in pairs.values()))
    out=mesh.with_suffix('.grim')
    a=args(mesh,out)
    a.update(frequencies_ghz=[1,3,6,10])
    s=solve(**a)
    print('warnings',s.get('warnings',()))
    with np.load(out) as g:
        return 10*np.log10(4*np.pi*abs(g['rcs_complex'][0,0,:,:2])**2)

if __name__=='__main__':
    with TemporaryDirectory(dir='.') as dd:
        d=Path(dd).resolve()
        plain,one,two=[check(d,i) for i in range(3)]
        print('f_GHz pol plain_dBsm one_dBsm two_dBsm one_minus_plain two_minus_plain')
        for f,r in zip([1,3,6,10],zip(plain,one,two)):
            for pol,(p,q,s) in zip(('VV','HH'),zip(*r)):
                print(f,pol,*[round(x,6) for x in (p,q,s,q-p,s-p)])
