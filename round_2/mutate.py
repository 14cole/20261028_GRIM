"""B5. Linux. Use a separate full checkout as lab, only after all other B probes.
Run from a disposable parent. No test source parsed or copied to the output.
Baseline must pass. A killed mutant must produce a failing test/error, a survivor
must pass the same number. Timeouts are inconclusive. Never edit either checkout.
"""
import ast,os,sys,shutil,tempfile,random,time,json,subprocess,re
from pathlib import Path
from collections import Counter
lab=Path("lab").resolve()
results=Path("mutants").resolve()
results.mkdir(exist_ok=True)
reports=Path("GRIM_Backend/reports")
def edits():
    rng=random.Random(81302)
    rows=[]
    for file in sorted((lab/reports).rglob("*.py")):
        src=file.read_text()
        lines=src.splitlines(True)
        tree=ast.parse(src)
        options={}
        for func in ast.walk(tree):
            if not isinstance(func,ast.FunctionDef):continue
            for n in ast.walk(func):
                if not hasattr(n,'lineno') or n.end_lineno!=n.lineno:continue
                line=lines[n.lineno-1].encode()
                old=line[n.col_offset:n.end_col_offset].decode()
                if len(old)>85:continue
                new=None
                if isinstance(n,ast.Compare) and len(n.ops)==1:
                    new='(not ('+old+'))'
                elif isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
                    left=n.left.end_col_offset
                    right=n.right.col_offset
                    op=line[left:right].decode().strip()
                    if op not in ('+','-','*','/'):continue
                    new=(line[n.col_offset:left]+{'+':b'-','-':b'+','*':b'/','/':b'*'}[op]+line[right:n.end_col_offset]).decode()
                elif isinstance(n,ast.Constant):
                    v=n.value
                    if isinstance(v,bool):new=repr(not v)
                    elif isinstance(v,(int,float)):new=repr(v+1)
                elif isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('min','max','sum','mean','median','argmin','argmax','ceil','floor'):
                    a=n.func.attr
                    b={'min':'max','max':'min','sum':'mean','mean':'median','median':'mean','argmin':'argmax','argmax':'argmin','floor':'ceil','ceil':'floor'}[a]
                    new=old.replace('.'+a+'(','.'+b+'(')
                if not new or old==new:continue
                changed=(line[:n.col_offset]+new.encode()+line[n.end_col_offset:]).decode()
                options.setdefault(n.lineno,[]).append((file.name,func.name,n.lineno,n.col_offset,old,new,changed))
        pool=[rng.choice(values) for values in options.values()]
        rng.shuffle(pool)
        limit={'workspace.py':49,'report.py':47,'statistics.py':33,'plot_data.py':38,'deck.py':20,'workflow.py':18,'image_imprinter.py':18,'figure_capture.py':12}.get(file.name,10)
        rows+=pool[:limit]
    rng.shuffle(rows)
    return [None]+rows

def run(i,edit):
    start=time.monotonic()
    log=results/f'{i:03}.log'
    with tempfile.TemporaryDirectory(dir=results) as d:
        root=Path(d)/'copy'
        shutil.copytree(lab,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
        if edit:
            name,fn,row,col,old,new,line=edit
            f=root/reports/name
            lines=f.read_text().splitlines(True)
            lines[row-1]=line
            f.write_text(''.join(lines))
            compile(f.read_text(),name,'exec')
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",QT_QPA_PLATFORM="offscreen",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",HOME=d,TMPDIR=d,XDG_CONFIG_HOME=d,XDG_CACHE_HOME=d)
        with log.open('w') as out:
            try:
                cmd=[sys.executable,'-m','unittest','discover','-s','GRIM_Backend/tests','-p','test_ppt_*.py']
                # #115 turns a division into a multiplication, inflating the height 5184-fold.
                # Confine its memory demand to this child on Linux.
                if i==115:
                    cmd=['prlimit','--as=6442450944','--core=0','--',*cmd]
                code=subprocess.run(cmd,cwd=root,env=env,stdout=out,stderr=out,timeout=1200).returncode
            except subprocess.TimeoutExpired:code=124
    msg=log.read_text(errors='replace')
    m=re.search(r'Ran (\d+) tests?',msg)
    return [i,edit[:6] if edit else None, code,int(m[1]) if m else 0,round(time.monotonic()-start,2)]
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    todo=edits()
    print('planned',len(todo)-1,Counter(x[0] for x in todo[1:]),flush=True)
    def save(r):
        (results/f'{r[0]:03}.json').write_text(json.dumps(r))
        print(r[0],r[2:],flush=True)
    if not (results/'000.json').exists():save(run(0,None))
    b=json.loads((results/'000.json').read_text())
    assert b[2]==0 and b[3]>0
    if '--baseline' not in sys.argv:
        with ThreadPoolExecutor(int(os.getenv('JOBS',4))) as pool:
            for r in pool.map(lambda i:run(i,todo[i]),[i for i in range(1,len(todo)) if not (results/f'{i:03}.json').exists()]):
                save(r)
