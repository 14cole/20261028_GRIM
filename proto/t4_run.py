"""Run from review root, after ref/t4_plane.py. See proto/t4.md."""
from pathlib import Path
import csv,math,sys,cmath
import numpy as np
sys.path[:0]=['src/tools/FREDDY','src/tools/GHOST','src']
import ibc.compute as c
print(c.__file__,flush=True)
assert Path(c.__file__).resolve()==Path('src/tools/FREDDY/ibc/compute.py').resolve()
from ibc.io import write_output
cases=list(csv.DictReader(open('cases/t4.csv')))
f=float(cases[0]['fGHz'])
wave=299792458/(f*1e9)
folder=Path('out').resolve()

def export():
    err=[]
    for r in cases:
        layer=c.LoadedLayer(float(r['d_inches'])*.0254, False,0,c.ConstantMaterial(complex(r['eps']),complex(r['mu'])),None)
        m=c.compute_angle_metrics(f,int(r['angle']),[layer],r['pol'].lower())
        g=cmath.rect(10**(m['metal_loss_db']/20),math.radians(m['metal_phase_deg']))
        err.append(abs(g-complex(r['gamma'])))
        if r['angle']=='0' and r['pol']=='TE':
            z=c.compute_stack_impedance(f,[layer],'pec')
            print(r['material'],z)
            write_output(folder/f"t4_{r['material']}.csv",[(f,z.real,z.imag)])
    print('Freddy max error',max(err))
    assert max(err)<1.e-6

def draw(kind,material,width,ppw):
    n=width*wave/2
    h=.24*wave
    if kind=='strip':
        pts=[(-n,0),(n,0),(n,-h),(-n,-h),(-n,0)]
    else:
        pts=[(0,0),(n,0),(n,-h),(0,-h)]
    segments=[dict(name='plate',seg_type=2,properties=[2,-ppw,int(bool(material)),0,0],
            point_pairs=[dict(x1=x,y1=y,x2=X,y2=Y) for (x,y),(X,Y) in zip(pts,pts[1:])])]
    return dict(title='plate',segment_count=1,segments=segments,ibcs=[['1',f't4_{material}.csv']] if material else [],dielectrics=[])
def solve(kind,material,width,ppw):
    snap=draw(kind,material,width,ppw)
    kwargs=dict(geometry_units='meters',material_base_dir=str(folder))
    if kind=='strip':
        from ghost_backend.twod.solver import solve_bistatic_rcs_2d
        angles=np.arange(0.,81.,5.)
        return solve_bistatic_rcs_2d(snap,[f],(90-angles).tolist(),(90+angles).tolist(),**kwargs)
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    return solve_monostatic_rcs_bor(snap,[f],[0.],workers=1,**kwargs)

def writer(kind):
    stream=open(folder/f't4_{kind}.csv','w')
    w=csv.writer(stream,lineterminator='\n')
    w.writerow('material angle pol gamma pec pec_expected width_lambda ppw amp pec_amp'.split())
    return stream,w

def body(kind,width,ppw):
    def rows(mat):
        ans=solve(kind,mat,width,ppw)
        print(kind,mat,width,ppw,ans['metadata'].get('panel_count'),flush=True)
        pairs={}
        for s in ans['samples']:
            if kind=='strip' and abs(s['theta_inc_deg']+s['theta_scat_deg']-180.)>1e-10:continue
            a=round(90-s['theta_inc_deg']) if kind=='strip' else 0
            p={'HH':'TE','VV':'TM'}[s['polarization']]
            pairs[a,p]=complex(s['rcs_amp_real'],s['rcs_amp_imag']),s['rcs_linear']
        return pairs
    bare=rows('')
    stream,w=writer(f'{kind}_{width}_{ppw}')
    for m in 'ME':
        skin=rows(m)
        for (a,p),(amp,lin) in skin.items():
            metal,ref=bare[a,p]
            expect=(2*math.pi*wave*width**2*math.cos(math.radians(a))**2 if kind=='strip' else
                4*math.pi*(math.pi*(width/2)**2*wave)**2)
            assert abs(lin/ref-abs(amp/metal)**2)<1e-9
            w.writerow((m,a,p,-amp/metal,ref,expect,width,ppw,amp,metal))
        stream.flush()
    stream.close()

if __name__=='__main__':
    if sys.argv[1]=='export':export()
    else:
        for params in sys.argv[2:]:
            body(sys.argv[1],*map(int,params.split('x')))
