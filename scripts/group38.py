"""Against full dense LU, audit every column and equation on exactly the same geometry."""
from runner38 import *
def batch(key):
    name,size,v,form,seed=key
    return name+str(size)+v+form+'@'+str(seed)

def worker(name,n,v,form,seed,tmp,arm,mode):
    from cases import cases,driver
    from ghost38 import setup,parse_geometry,build_geometry_snapshot,text,hm
    from study import run
    import contextlib,io
    orig=driver.shape
    if name=='skew2':
        tag=cases['skew2'].split(',')
        tag[0]=str(n)
        cases[name]=','.join(tag)
        def shape(count,core,kind):
            return build_geometry_snapshot(*parse_geometry(text('skew',count,v,core,0)))
        driver.shape=shape
    else:assert v=='sample' and form=='base' and int(cases[name].split(',')[0])==n
    changes=setup(form)
    if arm=='grouped':
        from pair38 import focus
        focus(hm)
    if seed!=20261017:
        init=hm.HMatrixOperator.__init__
        def seeded(self,*a,**kw):
            kw['seed']=seed
            init(self,*a,**kw)
        hm.HMatrixOperator.__init__=seeded
    use='Wq' if arm=='grouped' else arm
    with contextlib.redirect_stdout(io.StringIO()) as output:
        run(name,use,mode,tmp,0)
    r=json.loads(output.getvalue())
    assert form=='base' or set(changes)=={'TE','TM'},changes
    r.update(candidate=arm,id=batch((name,n,v,form,seed)),form=form,v=v,fit_seed=seed)
    if name=='skew2' and mode=='audit':
        x=np.load(Path(tmp)/(use+'-output.npy'))
        smooth=next(decode(z) for z in load('raw/reference.gz') if z['family']=='skew')
        r['physical_reference']=metric(x,smooth)
    print(json.dumps(r,allow_nan=False))

def one(key,arms=('dense','Wq','grouped'),mode='audit'):
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        for arm in arms:
            args=[*key,tmp,arm,mode]
            r=json.loads(subprocess.check_output([sys.executable,__file__,'child',json.dumps(args)],text=True))
            records.append(r)
    print(batch(key),mode,[(r['candidate'],r.get('over'),r['gates'],round(r['wall'],2)) for r in records],flush=True)
    return records

def grid():
    for k in ['test24','skew2']:
        for s in (20261017,1,3):
            yield (k,378 if k=='test24' else 328,'sample','base',s)
    yield ('skew2',656,'sample','base',20261017)
    for n in (328,656,1312):
        yield ('skew2',n,'mean','core',20261017)
    yield ('skew2',656,'mean','base',20261017)
    yield ('skew2',656,'sample','core',20261017)

def audit():
    for rows in parallel(list(grid()),3,one):yield from rows

def timing():
    keys=[('test24',378,'sample','base',3),('skew2',656,'mean','core',20261017)]
    for i in range(2):
        for order in [('Wq','grouped'),('grouped','Wq')]:
            for k in keys:yield from one(k,order,'time')

if __name__=='__main__':
    arg=sys.argv[1]
    if arg=='child':worker(*json.loads(sys.argv[2]))
    else:stream(sys.argv[2],audit() if arg=='audit' else timing())
