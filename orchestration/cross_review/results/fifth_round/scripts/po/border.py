"""border.py TREE: a plate with round front and rear, coated all over with one material, once as one block and once as two blocks with (nearly) the same impedance whose border runs along or near the front rounding"""
from shapes17 import *
ang=np.r_[np.arange(0,91,5.),np.arange(100,181,10.)]
def geo(p,g,ang,z):       # exact 2-D with an impedance all over, ohm
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    text='title: w\nsegment: w 2\nproperties: 2 -20 20 0 0\n'+''.join(f'{a[0]*INCH:.12g} {a[1]*INCH:.12g} {b[0]*INCH:.12g} {b[1]*INCH:.12g}\n' for a,b in zip(p,p[1:]))+f'IBCS_Resistances:\n20 constant {z.real:g} {z.imag:g} 0 0\nDielectrics:\n'
    with tempfile.TemporaryDirectory() as f:
        q=Path(f)/'w.geo'; q.write_text(text); s=load_geometry_snapshot(str(q),{})
    r=solve_monostatic_rcs_2d(s[0] if isinstance(s,tuple) else s,[g],list(ang),geometry_units='meters'); return np.stack([[x['rcs_db'] for x in r['co_solved_samples'][q]] for q in ('VV','HH')],1)+10*math.log10(2*g/.299792458)
def plate2(c,h,n): r=h/2; return orient(np.r_[arc(c/2-r,0,r,90,-180,n),arc(-c/2+r,0,r,270,-180,n)])
for thick,n,g,z in ((.12,8,3.,100+0j),(.25,8,3.,100+0j),(.12,8,3.,300+0j)):
    p=plate2(8,thick,n); t=extruded(p,2.); m=t.mean(1)/INCH; ex=geo(p,g,ang,z); eta=376.73; r=thick/2
    print(f'plate 8 x {thick} in, {n} steps, {g} GHz (r={r*g/11.80285:.3f} wl), {z.real:g} ohm; angle ',row(ang)); print('   exact HH',row(ex[:,1])); print('   exact VV',row(ex[:,0]))
    skins={'one block':np.ones(len(t),int),'border in the middle of the rounding':np.where(m[:,2]>0,1,2),'border at its end':np.where((m[:,0]>4-r)|(m[:,2]<0),1,2),'border .3 in behind':None,'front rounding its own block':np.where(m[:,0]>4-r,2,1)}
    for name,s in skins.items():
        if s is None: continue
        many=s.max(); Z=np.full((many,1),z/eta) if many>1 else np.array([z/eta]); 
        a,b=(db(field(MeshBody(MeshShape(t,skin=s),bounces=1),looks2(ang),g,q,impedance=Z)[:,0,:2],2.) for q in (False,True))
        for k,pol in ((1,'HH'),(0,'VV')): print(f'  {name:38s} {pol} old',drow((a-ex)[:,k])); print(f'  {"":38s} {pol} new',drow((b-ex)[:,k]),flush=True)
