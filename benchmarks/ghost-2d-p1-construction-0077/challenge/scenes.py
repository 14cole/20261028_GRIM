"""Defined polygonal boundaries in metres. No external files."""
import numpy as np
# name, chords per loop, GHz, polynomial degree
spec={
    'metal':(1536,2.15,1), 'magnet':(768,1.56,1), 'pair':(544,1.45,1),
    'shell':(672,1.37,1),'coat':(704,1.55,1),'curved2':(384,2.04,2),
    'curved3':(256,2.04,3),'grain':(736,1.13,1),
    'circleV':(768,4.09067885750509/(2*np.pi*.14*1e9/299792458.),1),
    'circleH':(768,2.0917551859147383/(2*np.pi*.14*1e9/299792458.),1)}
def geometry(b,name,n):
    t=-2*np.pi*np.arange(n)/n
    def curve(r,skew,offset=(0.,0.),theta=0.):
        a=t+theta
        s=1+skew*(np.cos(3*a+.6)+.41*np.sin(5*a-.2))
        return offset+np.column_stack([r*np.cos(t)*s,r*np.sin(t)*s])@np.array([[1.,.13],[.07,.824]])
    loops=[(3,'1 0',curve(.145,.126))]
    mat=['1 3.4 -0.08 1 0']
    if name.startswith('circle'):
        loops=[(3,'1 0',.14*np.column_stack([np.cos(t),np.sin(t)]))]
    elif name=='metal':
        loops=[(2,'0 0',curve(.181,.169))]
        mat=[]
    elif name=='magnet':
        mat=['1 5.2 -0.09 1.7 -0.04']
    elif name=='pair':
        loops=[(3,'1 0',curve(.091,.1,(-.114,.016))),(3,'2 0',curve(.084,.09,(.109,-.032),1.9))]
        mat+=['2 9 -0.14 1 0']
    elif name in ('shell','coat','grain'):
        loops.append((4 if name=='coat' else 5,'1 0' if name=='coat' else '1 2',curve(.052,.08,(.028,-.017),1.4)))
        if name=='coat':mat=['1 8.5 -1.8 1 0']
        else:mat+=['2 100 0 1 0' if name=='grain' else '2 11 -0.27 1 0']
    text=['Title: '+name]
    for j,(typ,m,xy) in enumerate(loops):
        text+=['Segment: interface'+str(j),f'properties: {typ} 1 0 {m}']
        for p,q in zip(xy,np.roll(xy,-1,axis=0)):
            text.append(' '.join('%.16g'%v for v in (*p,*q)))
    text+=['','IBCS_Resistances:','','Dielectrics:',*mat,'']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(text)))
