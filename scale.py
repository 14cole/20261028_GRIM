"""Additional geometry families reserved until the implementation was frozen."""
import os,sys,time,subprocess,json
from pathlib import Path
d=Path(__file__).resolve().parent
def new(key):
    from job import trial
    from probe import parse_geometry,build_geometry_snapshot
    lines=['Title: '+key]
    def add(code,count,materials,coords):
        lines.extend(['Segment: part'+str(len(lines)),'properties: %d %d %s'%(code,count,materials)])
        for a,b in zip(coords,coords[1:]+([] if code==1 else coords[:1])):
            lines.append(' '.join('%.14g'%(x*.001) for x in (*a,*b)))
        lines.append('')
    if key=='talon':
        add(2,408,'0 0 0',[(-321,-33),(-268,64),(-108,91),(-72,32),(-21,60),(56,18),
            (199,43),(260,-19),(97,-86),(-147,-106)])
        f=12.7
    elif key=='pebbles':
        add(3,176,'0 1 0',[(-216,-61),(-221,49),(-133,107),(-31,62),(-28,-46),(-127,-105)])
        add(3,193,'0 2 0',[(15,4),(69,100),(185,46),(164,-68),(78,-33)])
        f=6.35
    elif key=='sails':
        add(3,242,'0 1 0',[(-104,-14),(-52,47),(73,39),(117,-32),(-15,-75)])
        add(1,356,'10 0 0',[(-234,72),(-75,92),(65,134),(228,68)])
        add(1,318,'11 0 0',[(-211,-127),(22,-119),(146,-167)])
        f=6.8
    else:raise ValueError(key)
    lines+=['IBCS_Resistances:','10 linear 33 2 140 18','11 constant 48 -9 0 0','','Dielectrics:',
        '1 3.7 -0.2 1 0','2 2.24 -0.03 1.69 -0.018','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(trial.G),'meters',f,1
def run(key):
    folder=d/'work'/key
    def launch(arm,tag):
        t=time.monotonic()
        subprocess.run([sys.executable,'-B',str(d/'scale.py'),'worker',key,arm,tag],check=True)
        if tag.startswith('time'):(folder/(tag+'.wall')).write_text(str(time.monotonic()-t))
    for arm in ['stock','joint']:launch(arm,'compressed'+arm)
    launch('stock','ref')
    subprocess.run([sys.executable,'-B',str(d/'release.py'),key,'ref'],check=True)
    for j in range(3):
        arms=['stock','joint']
        if (j+(key=='pebbles'))%2:arms.reverse()
        for arm in arms:launch(arm,'timecompressed'+arm+str(j))
if __name__=='__main__':
    if sys.argv[1]=='worker':
        import job
        job.trial.specimen=new
        key,arm,tag=sys.argv[2:]
        job.main(key,'ref' if tag=='ref' else 'compressed',arm,tag)
    else:run(sys.argv[1])
