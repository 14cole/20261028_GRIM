"""Impact of impedance magnitude clipping in PO. Run from review root."""
from t4_run import c,csv,write_output,folder,math,np,f
from GRIM_Backend.po.calculation import coated_skin as skin
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
def db(z):return 20*math.log10(abs(z))
rows=list(csv.DictReader(open('cases/t4_limits.csv')))
path=folder/'t4_sheet.csv'
points=np.array([[-.5,-.5,0],[.5,-.5,0],[.5,.5,0],[-.5,.5,0]])
import sys
if "fine" in sys.argv:
    points=np.vstack([points,[0.,0.,0.]])
    triangles=points[[[0,1,4],[1,2,4],[2,3,4],[3,0,4]]]
else:triangles=points[[[0,1,2],[2,3,0]]]
mesh=MeshBody(MeshShape(triangles),bounces=1)
def broadside(z):
    return mesh.fields([[0.,0.,1.]],[f],impedance=z,workers=1)[0,0,0]
pec=broadside(None)
errors=[]
for r in rows:
    a,p,rs=float(r['angle']),r['pol'],float(r['sheet_ohm'])
    if not a and p=='TE':
        layers=[c.LoadedLayer(0,False,0,None,None,True,rs),
                c.LoadedLayer(float(r['d_inches'])*.0254,False,0,c.ConstantMaterial(complex(r['eps']),complex(r['mu'])),None)]
        z=c.compute_stack_impedance(f,layers,'pec')
        assert abs(z-complex(r['zout']))<1e-9
        write_output(path,[(f,z.real,z.imag)])
        raw=skin.skin_impedance(path,[f])
        clipped=skin.bounded(raw)
        print('ohms',rs,z,clipped*skin.ETA0,'mesh normal Γ',-broadside(raw)/pec,'expect',complex(r['gamma_ibc']))
    b=math.cos(math.radians(a))
    def facet(z):return -skin.facet_return(z,b,0.,1.)[int(p=='TE')][0]
    expected=complex(r['gamma_ibc'])
    assert abs(facet(raw)-expected)<1e-9
    g=facet(clipped)
    errors.append((abs(g-expected),db(g/expected)))
    if a>=89.98 and p=='TM':
        print(rs,a,p,'exact',r['db_exact'],'scalar',db(expected),'PO',db(g))
print('samples above 1e-6',sum(e>1e-6 for e,d in errors),'above 3dB',sum(abs(d)>3 for e,d in errors),'of',len(errors))
