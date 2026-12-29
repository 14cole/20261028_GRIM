"""T11 additional pass. Use one process per group."""
from t11 import *
from ibc import worst_case as wc
def change(module,func,old,new):
    path=Path(module.__file__)
    src=path.read_text()
    node=next(v for v in ast.parse(src).body if getattr(v,'name',None)==func)
    pos=src.index(old,src.index('def '+func+'('))
    line=src.count('\n',0,pos)+1
    assert line<=node.end_lineno
    code=compile(src[:pos]+new+src[pos+len(old):],str(path),'exec')
    target=next(co for co in code.co_consts if isinstance(co,types.CodeType) and co.co_name==func)
    return path.stem,line,func,old,new,getattr(module,func),'__code__',target
def variants(group):
    if group=='search':
        for item in mutations(group):
            if item[2] in ('LAST_STEP','STARTS','START_DISTANCE') or item[3] in ('p + q','p - q','kz * kz','z0 / layer'):yield item
        for key,val in [('MAX_STEPS',5),('FIRST_STEP',.5),('LAST_STEP',.125)]:
            line=next(i for i,l in enumerate(Path(wc.__file__).read_text().splitlines(),1) if key in l.split('=')[0])
            yield 'worst_case',line,key,str(getattr(wc,key)),str(val),wc,key,val
        yield change(wc,'_climb','>= LAST_STEP','> LAST_STEP')
        yield change(wc,'_climb','+ 1e-9','+ 0.01')
    else:
        yield from mutations('mix')
        for expr in ('s += f * cmath.log(col[i])','f * cmath.exp(cmath.log(col[i]) / 3.0)'):
            part='zip(fractions, cols)'
            src=Path(c.__file__).read_text()
            k=src.index(expr)
            a,b=sorted([k,src.rindex(part,0,k) if 's +=' in expr else src.index(part,k)])
            old=src[a:b+(len(expr) if 's +=' in expr else len(part))]
            yield change(c,'_combine_columns',old,old.replace(part,'zip(reversed(fractions), cols)'))
        yield change(c,'_combine_columns','col[i] + 2.0 * h','col[i] + 2.15 * h')
def readings(group,expanded=False):
    if group=='search':
        for j in json.load(open('cases/t2.json')):
            if j.get('independent') or not expanded and j['name'] not in ('M1','M2','M4','S3'):continue
            layers=[]
            if j['R']:layers.append(c.LoadedLayer(0,False,0,None,None,True,j['R']))
            for t,e,m,l in j['layers']:
                layers.append(c.LoadedLayer(t*.0254,False,0,c.ConstantMaterial(e*(1-1j*l),m*(1-1j*l)),None))
            cfg=c.UncertaintyConfig(True,*[100*x for x in j['tol']])
            box=wc.SharedBox(j['GHz'],layers,cfg)
            got=wc.highest(wc.Scattering(j['GHz'],[0.],'te',box),range(len(j['GHz'])),box.starts)[0].max()
            yield j['name'],j['lower'],float(got)
    else:
        for j in json.load(open('cases/t11.json'))+json.load(open('cases/t11extra.json')):
            cols=lambda k:[[complex(z)] for z in j[k]]
            x=j['x']
            tab=c.combine_mix([j['f']],cols('e'),cols('m'),[1-x,x],j['key'])
            ls=[c.LoadedLayer(j['t']*.0254,False,0,tab,None)]
            got=c.compute_angle_metrics_many([j['f']],0.,ls,'te')['metal_loss_db'][0]
            yield [j['key'],j['f'],j['t']],j['db'],float(got)
def drive_extra(group):
    classes=['test_worst_case.Search.test_zero_tolerances_leave_the_nominal_stack',
             'test_worst_case.Search.test_only_the_tolerances_in_use_move',
             'test_worst_case.Search.test_the_whole_grid_has_the_highest_of_its_points',
             'test_worst_case.Pages'] if group=='search' else ['test_mixing','test_particle_shape.MaxwellGarnett']
    order=[]
    for t in tests(classes):
        start=time.process_time()
        res=run(t)
        assert res.wasSuccessful() and not res.skipped,t.id()
        order.append((time.process_time()-start,t.id()))
    ids=[k for _,k in sorted(order)]
    print('baseline',ids,flush=True)
    clean=list(readings(group))
    for idx,(mod,line,name,old,new,owner,attr,target) in enumerate(variants(group)):
        original=getattr(owner,attr)
        try:
            setattr(owner,attr,target)
            record=dict(group=group,index=idx,module=mod,line=line,name=name,old=old,new=new,killed=None)
            for t in tests(ids):
                res=unittest.TestResult()
                res.failfast=True
                t.run(res)
                if not res.wasSuccessful():
                    record['killed']=t.id()
                    break
            if not record['killed']:
                dirty=list(readings(group))
                points=[(abs(x-y),key,ref,x,y) for (key,ref,x),(_,_,y) in zip(clean,dirty)]
                delta,key,ref,x,y=max(points,key=lambda p:p[0])
                record.update(delta=delta,witness=key,reference=ref,before=x,after=y)
            print(json.dumps(record),flush=True)
        finally:setattr(owner,attr,original)
if __name__=='__main__':drive_extra(sys.argv[1])
