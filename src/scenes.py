"""Defined polygonal boundaries in metres. No external files."""
import numpy as np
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
