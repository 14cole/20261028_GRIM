"""Warm imports and forked copy-on-write module images."""
from campaign import *
import gc,types,importlib,traceback
def index(code):
    yield (code.co_qualname,code.co_firstlineno),code
    for item in code.co_consts:
        if isinstance(item,types.CodeType):yield from index(item)
def swap(m):
    p=root/m['file']
    lines=p.read_bytes().splitlines(keepends=True)
    s=lines[m['line']-1]
    assert s[m['start']:m['end']].decode()==m['old']
    lines[m['line']-1]=s[:m['start']]+m['new'].encode()+s[m['end']:]
    edited=dict(index(compile(b''.join(lines),str(p),'exec')))
    hits=0
    for fn in funcs[m['file']]:
        code=fn.__code__
        key=(code.co_qualname,code.co_firstlineno)
        if key in edited and code!=edited[key]:
            fn.__code__=edited[key]
            hits+=1
    if not hits:raise ValueError('no changed code')
def test(m):
    for j,name in enumerate(m['tests']):
        suite=unittest.defaultTestLoader.loadTestsFromName(name)
        result=unittest.TestResult(); result.failfast=True
        suite.run(result)
        if not result.wasSuccessful():
            what=(result.failures+result.errors)[0][1].strip().splitlines()[-1]
            return dict(i=m['i'],status='assert' if result.failures else 'error',tests=j+1,stop=name,why=what[:250])
        if result.skipped:return dict(i=m['i'],status='skip',tests=j+1,stop=name)
    return dict(i=m['i'],status='survive',tests=len(m['tests']))
if __name__=='__main__':
    sys.path.insert(0,str(src/'tests'))
    cases=list(map(json.loads,(here/'cases.jsonl').read_text().splitlines()))
    tests=list(dict.fromkeys(t for m in cases for t in m['tests']))
    for name in tests:importlib.import_module(name.split('.')[0])
    funcs={f:[] for f in {m['file'] for m in cases}}
    for f in funcs:importlib.import_module('ghost_backend.twod.'+f[:-3].replace('/','.'))
    if sys.argv[1]=='control':
        print(json.dumps(test(dict(i=-1,tests=tests))));sys.exit()
    for obj in gc.get_objects():
        if isinstance(obj,types.FunctionType):
            path=obj.__code__.co_filename
            if path.startswith(str(root)+'/'):
                f=path[len(str(root))+1:]
                if f in funcs:funcs[f].append(obj)
    gc.freeze()
    for m in cases:
        if m['i']%int(sys.argv[1])!=int(sys.argv[2]):continue
        pid=os.fork()
        if not pid:
            try:
                with contextlib.redirect_stdout(sys.stderr):swap(m);result=test(m)
                print(json.dumps(result),flush=True)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        if os.waitpid(pid,0)[1]:print(json.dumps(dict(i=m['i'],status='harness')),flush=True)
