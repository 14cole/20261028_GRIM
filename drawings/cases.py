"""Construct deterministic archived .geo drawings without importing GHOST."""
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from random import Random
import csv,sys
SEED=810000
ACTIONS=['base','inches','move','mirror','split','turn','air']
BROKEN=['no_properties','double_properties','short_properties','long_properties','short_coordinates','long_coordinates','text_point','empty_name','bad_quote','bad_title','property_first','bad_taper','bad_ibc_number','bad_epsilon','bad_flag','bad_csv','zero_edge','nan','infinity','fractional_N','missing_material','missing_ibc','active_medium','active_ibc','invalid_type','break_chain','reverse_edge','empty_segment','no_segments','overlap','cross','off_axis_or_open']
def drawing(i):
    seed=SEED+i
    rng=Random(seed)
    mode='bor' if i%2 else '2d'
    action='single'
    bad=''
    group=-1
    units='meters'
    if i<28:
        mode='2d'
        group=i//7
        action=ACTIONS[i%7]
    elif i<43:
        mode='bor'
        group=4+(i-28)//5
        action=ACTIONS[(i-28)%5]
    elif i<107:mode='2d'
    elif i<115:mode='bor'
    elif i<123:bad='header_mismatch'
    else:bad=rng.choice(BROKEN)
    # Linked cases share dimensions, but have their own seed, name and rendering.
    g=Random(8100000+group) if group>=0 else rng
    w=g.uniform(.032,.068)
    h=g.uniform(.031,.057)
    t=g.uniform(.04,.3)
    if mode=='2d':
        p=[(-.5*w,-.5*h),(-.5*w,.5*h),((.5-t)*w,.5*h),(.5*w,-.5*h),(-.5*w,-.5*h)]
    else:
        p=[(0.,.5*h),(.5*w,.5*h),((.5-t)*w,-.5*h),(0.,-.5*h)]
    if action=='move':
        p=[(x+(.017 if mode=='2d' else 0),y-.023) for x,y in p]
    if action=='mirror':p=[(x,-y) for x,y in p[::-1]]
    if action=='turn':p=[(-y,x) for x,y in p]
    if action=='split':p.insert(1,tuple((x+y)/2 for x,y in zip(p[0],p[1])))
    if action=='inches':
        units='inches'
        p=[(x/.0254,y/.0254) for x,y in p]
    title='Title: fuzzer %d'%seed
    name='Segment: "case %s" 2'%seed
    mesh=-20 if group>=0 else g.choice([0,-14,-18,-22])
    prop='properties: 2 %d 0 0 0'%mesh
    ibc=[]
    diel=[]
    if not bad and group<0:
        if i%4==1 and mode=='2d':
            name=name[:-1]+'3'
            prop='properties: 3 %d 0 1 0'%mesh
            diel=['1 %.12g -0.05 1 0'%g.uniform(1.25,4.5)]
        elif i%4==2:
            ibc=['11 constant %.12g 0 0 0'%g.uniform(12,230)]
            prop='properties: 2 %d 11 0 0'%mesh
        elif i%4==3 and mode=='2d':
            p=p[:3]
            name=name[:-1]+'1'
            prop='properties: 1 %d 11 0 0'%mesh
            ibc=['11 constant %.12g -20 0 0'%g.uniform(10,350)]
    if bad=='zero_edge':p.insert(1,p[0])
    if bad=='overlap':p[2:2]=[p[0],p[1]]
    if bad=='cross':p[1],p[2]=p[2],p[1]
    if bad=='off_axis_or_open':p[-1]=(p[-1][0]+.003,p[-1][1])
    def render(points):return ['%.17g %.17g %.17g %.17g'%(*a,*b) for a,b in zip(points,points[1:])]
    rows=render(p)
    extra=[]
    if action=='air':
        extra=['Segment: layer 4','properties: 4 -20 0 1 0']+rows
        rows=render([(1.5*x,1.5*y) for x,y in p])
        name=name[:-1]+'3'
        prop='properties: 3 -20 0 1 0'
        diel=['1 1 0 1 0']
    if bad=='no_properties':prop=''
    if bad=='double_properties':prop+='\n'+prop
    if bad=='short_properties':prop=prop[:-2]
    if bad=='long_properties':prop+=' 1'
    if bad=='short_coordinates':rows[0]=' '.join(rows[0].split()[:3])
    if bad=='long_coordinates':rows[0]+=' 5'
    if bad in ('text_point','nan','infinity'):rows[0]=dict(text_point='???',nan='nan',infinity='-Inf')[bad]+' '+' '.join(rows[0].split()[1:])
    if bad=='bad_quote':name='Segment: "unclosed 2'
    if bad=='empty_name':name='Segment: "" 2'
    if bad=='bad_title':title=title.replace(':','')
    if bad=='property_first':name,prop=prop,name
    if bad=='bad_taper':ibc=['1 power 1 0 0 0']
    if bad=='bad_ibc_number':ibc=['1 constant 1 inf 0 0']
    if bad=='bad_epsilon':diel=['1 NaN 1 0 0']
    if bad=='bad_flag':diel=['-1 1 0 1 0']
    if bad=='bad_csv':ibc=['1 folder/a.csv']
    if bad=='fractional_N':prop='properties: 2 3.75 0 0 0'
    if bad in ('missing_material','active_medium'):
        name=name[:-1]+'3'
        prop='properties: 3 0 0 12 0'
        if bad=='active_medium':diel=['12 2.5 0.02 1 0']
    if bad in ('missing_ibc','active_ibc'):
        prop='properties: 2 0 11 0 0'
        if bad=='active_ibc':ibc=['11 constant -50 0 0 0']
    if bad=='invalid_type':prop='properties: 8 0 0 0 0'
    if bad=='break_chain':rows[1]='0.33 '+' '.join(rows[1].split()[1:])
    if bad=='reverse_edge':rows[1]=' '.join(rows[1].split()[2:]+rows[1].split()[:2])
    if bad=='empty_segment':rows=[]
    if bad=='no_segments':name=prop='';rows=[]
    if bad=='header_mismatch':name=name[:-1]+'3'
    sep=rng.choice(['\n','\r\n'])
    text=sep.join([title,'',name,prop,*rows,*extra,'','IBCS_Resistances:',*ibc,'Dielectrics:',*diel,''])
    return dict(id=i,seed=seed,mode=mode,units=units,group=group,action=action,defect=bad,file='%05d.geo'%i),text
if __name__=='__main__':
    with ZipFile('drawings.zip','w') as z, open('seeds.csv','w',newline='') as f:
        for i in range(10000):
            c,text=drawing(i)
            if i==0:
                writer=csv.DictWriter(f,list(c),lineterminator='\n')
                writer.writeheader()
            writer.writerow(c)
            z.writestr(ZipInfo(c['file']),text.encode(),compress_type=ZIP_DEFLATED)
