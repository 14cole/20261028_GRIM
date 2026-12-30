"""Limit check of the submitted operator. No plate solution required."""
from launch import *
import warnings
from ghost_backend.twod.preparation import prepare_geometry
sys.path.insert(0,str(root.parent/'reference'))
from mirror import mirror
def airtext(unit,d=.02,count=16):
    scale=wave/(.0254 if unit=='inches' else 1)
    text=geo('metal',count,unit)
    lines=text.splitlines()
    last=lines[-3].split()
    r=last[0];end=last[2];z='%.17g'%(d*scale)
    return '\n'.join(lines[:-3]+['Segment: top 3','properties: 3 0 0 1 0',
            f'{r} 0 {r} {z}', f'{r} {z} {end} {z}', 'Segment: floor 4','properties: 4 0 0 1 0',
            f'{r} 0 {end} 0','IBCS_Resistances:', 'Dielectrics:','1 1 0 1 0',''])
def check(unit,d):
    text=airtext(unit,d)
    snap=build_geometry_snapshot(*parse_geometry(text))
    skin,radii,jobs=ft._runs(snap,unit,10,True,1.5)
    _,_,mat,scale=prepare_geometry(jobs[-1][3],None,unit,mode='bor')
    t=np.array([0.,70.,89.,89.9,90.])
    ref=mirror(t,.15,.15)[0]*wave
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        vv,hh=ft.skin_admittances(skin,mat,10,scale,t)
        out,res=ft.endless_skin(np.tile(ref,(4,1)),radii,2*np.pi*scale/wave,t,vv)
    c=np.cos(np.radians(t));c[-1]=0.
    law=1j*c*np.tan(2*np.pi*d*c)
    bare,_=ft.endless_skin(np.tile(ref,(4,1)),radii,2*np.pi*scale/wave,t,np.zeros(len(t)))
    fixed,_=ft.endless_skin(np.tile(ref,(4,1)),radii,2*np.pi*scale/wave,t,law)
    assert np.max(abs(law[:-1]-vv[:-1]))<1e-10
    print(unit,'d',d,'VV law at 90 degrees',vv[-1],'vs',law[-1],'/ manufactured transfer uncoated, air, air limit',abs(bare[-1]),abs(out[-1]),abs(fixed[-1]),'/ independent actual VV magnitude (m)',abs(ref[-1]),'warnings',len(w))
    return text
if __name__=='__main__':
    for d in (.01,.02,.04,.06):
        for u in ['meters','inches']:check(u,d)
