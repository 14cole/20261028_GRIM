"""Run from bench. Python 3.12, Linux. Isolate each variant by fork + private file."""
from pathlib import Path
import ast,os,sys,time,json,random,subprocess,unittest,contextlib,tempfile,shutil
here=Path(__file__).resolve().parent
src=here.parents[1]/'grim/tools/GHOST'
root=src/'ghost_backend/twod'
modules='polynomial_near sheet_dielectric thin_layer type3_material direct_flux bounded_regions corner_grading sheet_pec marking refinement'.split()
files=['assembly/kernels','assembly/mass','assembly/direct_flux','assembly/thin_gap','assembly/separation',
       'basis','operators','polynomial_quadrature','formulations/dielectric','formulations/sheet','formulations/robin',
       'formulations/sheet_dielectric','formulations/thin_layer','formulations/regions','formulations/combined_regions','adaptive_geometry','geometry']
def candidates():
    for f in files:
        path=root/(f+'.py')
        lines=path.read_text().splitlines()
        tree=ast.parse(path.read_text())
        for fn in ast.walk(tree):
            if not isinstance(fn,ast.FunctionDef):continue
            for node in ast.walk(fn):
                if getattr(node,'end_lineno',None) is None or node.lineno!=node.end_lineno:continue
                s=lines[node.lineno-1].encode()
                a,b=node.col_offset,node.end_col_offset
                old=s[a:b].decode()
                def mut(kind,new):
                    return dict(file=f+'.py',function=fn.name,line=node.lineno,start=a,end=b,kind=kind,old=old,new=new)
                if isinstance(node,ast.Compare) and len(node.comparators)==1:
                    c=node.comparators[0]
                    if isinstance(c,ast.Constant) and c.value in ('TM','TE'):
                        yield mut('polarization',old.replace(c.value,{'TM':'TE','TE':'TM'}[c.value]))
                if isinstance(node,ast.Attribute) and isinstance(node.ctx,ast.Load):
                    for i,j in [('eps_plus','mu_plus'),('eps_minus','mu_minus'),('k_plus','k_minus'),('eps_minus','eps_plus'),('mu_minus','mu_plus')]:
                        if node.attr in (i,j):yield mut('medium',old[:-len(node.attr)]+(i if node.attr==j else j))
                if isinstance(node,ast.Constant) and type(node.value) is float and node.value==.5:
                    yield mut('half','0.49')
                if isinstance(node,ast.Name) and isinstance(node.ctx,ast.Load) and node.id in ('obs_order','src_order','quadrature_order'):
                    yield mut('quadrature','max(2, '+old+'-2)')
                if isinstance(node,ast.BinOp) and len(old)<110 and not any(x in old for x in ['len(','shape','size','index','range(','np.int','str(','path','%','count','dtype']):
                    if isinstance(node.op,(ast.Add,ast.Sub)) and node.left.end_lineno==node.right.lineno:
                        l=node.left.end_col_offset; r=node.right.col_offset
                        mid=s[l:r].decode()
                        op='+' if isinstance(node.op,ast.Add) else '-'
                        if op in mid and not any(isinstance(v,ast.Constant) and isinstance(v.value,str) for v in ast.walk(node)):
                            yield mut('sign',(s[a:l].decode()+mid.replace(op,'-' if op=='+' else '+',1)+s[r:b].decode()))
                    if isinstance(node.op,(ast.Mult,ast.Div,ast.MatMult)) and not any(isinstance(v,ast.Constant) and isinstance(v.value,str) for v in ast.walk(node)):
                        yield mut('factor','(1.01*('+old+'))')
def flatten(s):
    if isinstance(s,unittest.TestSuite):
        for t in s:yield from flatten(t)
    else:yield s
def baseline():
    sys.path.insert(0,str(src/'tests'))
    M=sys.monitoring
    M.use_tool_id(4,'line')
    covered=set()
    cache={}
    def cb(code,line):
        f=code.co_filename
        if f not in cache:cache[f]=f[len(str(root))+1:] if f.startswith(str(root)+'/') else ''
        if cache[f]:covered.add((cache[f],line))
        return M.DISABLE
    M.register_callback(4,M.events.LINE,cb)
    for mod in modules:
        for t in flatten(unittest.defaultTestLoader.loadTestsFromName('test_twod_'+mod)):
            covered.clear(); M.restart_events(); M.set_events(4,M.events.LINE)
            start=time.monotonic()
            with contextlib.redirect_stdout(sys.stderr):
                r=t.run()
            M.set_events(4,0)
            print(json.dumps(dict(name=t.id(),seconds=time.monotonic()-start,ok=r.wasSuccessful() and not r.skipped,
                reason=str(r.errors+r.failures+r.skipped)[:500],lines=sorted(covered))),flush=True)
def select():
    base=[json.loads(s) for s in (here/'frozen.jsonl').read_text().splitlines()]
    hits={}
    for t in sorted(base,key=lambda r:r['seconds']):
        if t['ok'] and t['seconds']<=2:
            for f,l in t['lines']:hits.setdefault((f,l),[]).append(t['name'])
    pool={}
    for m in candidates():
        if not (tests:=hits.get((m['file'],m['line']))):continue
        m['tests']=tests
        pool[str(m)]=m
    rng=random.Random(8106)
    bykind={}
    for m in pool.values():bykind.setdefault(m['kind'],[]).append(m)
    for v in bykind.values():rng.shuffle(v)
    seen=set()
    for i in range(300):
        active=[k for k,v in bykind.items() if v]
        k=active[i%len(active)]
        v=bykind[k]; m=v.pop()
        seen.add((m['file'],m['line']))
        print(json.dumps(dict(i=i,**m)))
def child(m):
    # Place a private module tree first. Only the source under mutation differs.
    sys.path.insert(0,str(src/'tests'))
    with tempfile.TemporaryDirectory(dir=here) as temp:
        pkg=Path(temp)/'ghost_backend'
        pkg.mkdir()
        for p in (src/'ghost_backend').iterdir():
            if p.name!='twod':(pkg/p.name).symlink_to(p)
        shutil.copytree(root,pkg/'twod',copy_function=os.symlink)
        p=pkg/'twod'/m['file']
        lines=p.read_bytes().splitlines(keepends=True)
        s=lines[m['line']-1]
        assert s[m['start']:m['end']].decode()==m['old']
        lines[m['line']-1]=s[:m['start']]+m['new'].encode()+s[m['end']:]
        p.unlink()
        p.write_bytes(b''.join(lines))
        sys.path.insert(0,temp)
        import ghost_backend.twod
        assert Path(ghost_backend.twod.__file__).parent==pkg/'twod'
        for j,name in enumerate(m['tests']):
            suite=unittest.defaultTestLoader.loadTestsFromName(name)
            result=unittest.TestResult(); result.failfast=True
            suite.run(result)
            if not result.wasSuccessful():
                what=(result.failures+result.errors)[0][1].strip().splitlines()[-1]
                return dict(i=m['i'],status='assert' if result.failures else 'error',tests=j+1,stop=name,why=what[:250])
            if result.skipped:return dict(i=m['i'],status='skip',tests=j+1,stop=name)
        return dict(i=m['i'],status='survive',tests=len(m['tests']))
def run():
    import numpy,scipy.linalg,scipy.sparse,scipy.special,scipy.interpolate,scipy.optimize,psutil
    for line in (here/'cases.jsonl').read_text().splitlines():
        m=json.loads(line)
        if len(sys.argv)>2 and m['i']%int(sys.argv[2])!=int(sys.argv[3]):continue
        pid=os.fork()
        if not pid:
            try:
                with contextlib.redirect_stdout(sys.stderr):result=child(m)
                print(json.dumps(result),flush=True)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        if os.waitpid(pid,0)[1]:print(json.dumps(dict(i=m['i'],status='harness')),flush=True)
if __name__=='__main__':globals()[sys.argv[1]]()
