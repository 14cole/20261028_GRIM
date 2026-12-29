"""border3.py TREE: thin plate, its front rounding coated with another material than the rest; exact 2-D with two impedances"""
from shapes17 import *
ang=np.array([0,3.,6,10,15,20,30,40,50,60])
def geo2(parts,g,ang):       # parts: [(points, ohm)], one closed outline in order
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    text='title: w\n'; ib=''
    for i,(p,z) in enumerate(parts):
        f=20+i; text+=f'segment: s{i} 2\nproperties: 2 -20 {f} 0 0\n'+''.join(f'{a[0]*INCH:.12g} {a[1]*INCH:.12g} {b[0]*INCH:.12g} {b[1]*INCH:.12g}\n' for a,b in zip(p,p[1:])); ib+=f'{f} constant {z.real:g} {z.imag:g} 0 0\n'
    text+='IBCS_Resistances:\n'+ib+'Dielectrics:\n'
    with tempfile.TemporaryDirectory() as f:
        q=Path(f)/'w.geo'; q.write_text(text); s=load_geometry_snapshot(str(q),{})
    r=solve_monostatic_rcs_2d(s[0] if isinstance(s,tuple) else s,[g],list(ang),geometry_units='meters'); return np.stack([[x['rcs_db'] for x in r['co_solved_samples'][q]] for q in ('VV','HH')],1)+10*math.log10(2*g/.299792458)
c=8.
def parts(r,n,z1,z2):
    front=[tuple(p) for p in arc(c/2-r,0,r,90,-180,n)]; rear=[tuple(p) for p in arc(-c/2+r,0,r,270,-180,n)]
    return [(front,z1),([front[-1]]+rear+[front[0]],z2)]
def plate2(r,n): return orient(np.r_[arc(c/2-r,0,r,90,-180,n),arc(-c/2+r,0,r,270,-180,n)])
print('less exact; angle',' '*60,row(ang))
for thick,g,z1,z2 in ((.25,3.,300+0j,100+0j),(.25,3.,100+0j,300+0j),(.25,3.,300+0j,1e-3+0j),(.25,1.5,100+100j,1e-3+0j)):
    r=thick/2; ex=geo2(parts(r,24,z1,z2),g,ang); e2=geo2(parts(r,48,z1,z2),g,ang); print(f'{thick} in thick, {g} GHz, front {z1} ohm, rest {z2} ohm; exact HH',row(ex[:,1]),' VV',row(ex[:,0]),' finer mesh of the exact one moves it by',round(float(np.abs(e2-ex).max()),2))
    for n in (3,6,12,24):
        t=extruded(plate2(r,n),2.); m=t.mean(1)/INCH; s=np.where(m[:,0]>c/2-r,1,2); Z=np.array([[z1/376.73],[z2/376.73]])
        o,w=(db(field(MeshBody(MeshShape(t,skin=s),bounces=1),looks2(ang),g,q,impedance=Z)[:,0,:2],2.)-ex for q in (False,True))
        print(f'   {n:2d} steps HH before {drow(o[:,1])} | after {drow(w[:,1])}'); print(f'            VV before {drow(o[:,0])} | after {drow(w[:,0])}',flush=True)
