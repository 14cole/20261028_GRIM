"""Compare the old and translation-only lookup; all incident waves, geometry, and matrices otherwise as in the frontier prototype."""
from pathlib import Path
import argparse, json, os, runpy, shutil, subprocess, sys, tempfile
from functools import partial
import numpy as np
from identity import identity, rekey
here=Path(__file__).resolve().parent

def worker(root,main,case,L,s,method):
    local=root/"local";sys.path.insert(0,str(local))
    import shapes
    if method=="translation":
        shapes.decompose=partial(rekey,shapes.decompose)
    script=root/"proxy/direct_moments.py"
    sys.argv=[str(script),str(main),case,str(L),str(s),"5"]
    runpy.run_path(str(script),run_name="__main__")

def shape_controls(survey):
    sys.path.insert(0,str(survey))
    import t2_fixtures as fx
    q=fx.Q.copy(); shifted=q+np.array([.06,.01]); near=shifted.copy(); near[1,0]=np.nextafter(near[1,0],np.inf)
    rev=q[::-1]; rotation=fx.rot(q,25); reorigin=np.roll(q,1,axis=0)
    rows={}
    for case,polys in fx.cases().items():rows[case]=identity(polys,['PEC']*len(polys))
    for title,pair,keys,expected in [
        ("translation",[q,shifted],["PEC","PEC"],[0,0]),
        ("one_ulp_vertex_perturbation",[q,near],["PEC","PEC"],[0,1]),
        ("different_electrical_type",[q,shifted],["PEC","dielectric"],[0,1]),
        ("different_medium",[q,shifted],[("dielectric",2.7),("dielectric",2.8)],[0,1]),
        ("rotated",[q,rotation],["PEC","PEC"],[0,1]),
        ("reversed",[q,rev],["PEC","PEC"],[0,1]),
        ("cyclic_renumbering",[q,reorigin],["PEC","PEC"],[0,1])]:
        got=identity(pair,keys);assert got==expected,(title,got);rows[title]=got
    from itertools import permutations
    for name,expected in [('rep3',1),('mix5',3)]:
        geoms=fx.cases()[name]
        counts=[len(set(identity(list(q),['PEC']*len(q)))) for q in permutations(geoms)]
        assert all(v==expected for v in counts)
        rows[name+'_permutations']={'distinct':expected,'orders_verified':len(counts)}
    rows["claude_12_decimal_near_clone_aliased"]=np.array_equal(np.round(shifted-(shifted.max(axis=0)+shifted.min(axis=0))/2,12),
                                                               np.round(near-(near.max(axis=0)+near.min(axis=0))/2,12))
    return rows

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("survey",type=Path);ap.add_argument("multipole",type=Path);ap.add_argument("main",type=Path);ap.add_argument("--worker",nargs=4);ap.add_argument("--out",type=Path,default=here/"results/lookup")
    a=ap.parse_args()
    if a.worker:
        case,L,s,mode=a.worker;worker(a.multipole.resolve(),a.main.resolve(),case,int(L),int(s),mode);sys.exit()
    survey=a.survey.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True);main=a.main.resolve()
    report={"group_controls":shape_controls(survey),"jobs":[]}
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"multipole"; (root/"proxy/results").mkdir(parents=True);(root/"local").mkdir()
        for sub in ["proxy/direct_moments.py","local/shapes.py"]:
            shutil.copy(a.multipole/sub,root/sub)
        for case in ["rep3","mix5"]:
            shutil.copy(survey/"inputs"/(case+".geo"),root/"local"/(case+".geo"))
            # Alternate order between fixtures. For rep3 both tested resolution levels are charged.
            levels=[(8,12),(12,24)] if case=="rep3" else [(12,24)]
            for L,s in levels:
                for mode in (["old","translation"] if (case=="rep3" and L==8) or case=="mix5" else ["translation","old"]):
                    tag=f"{case}-L{L}-s{s}-{mode}";src=root/"proxy/results"/f"{case}-5-l{L}-s{s}-q32"
                    sink=out/tag
                    cmd=[sys.executable,str(survey/"tree.py"),str(sink)+".tree.json",sys.executable,__file__,str(survey),str(root),str(main),"--worker",case,str(L),str(s),mode]
                    proc=subprocess.run(cmd,env=env,capture_output=True,text=True)
                    (out/(tag+".log")).write_text(proc.stdout+proc.stderr)
                    if proc.returncode!=0 or not src.with_suffix('.npz').exists():raise RuntimeError(proc.stderr+proc.stdout)
                    for ext in (".json",".npz"):
                        shutil.move(str(src)+ext,str(sink)+ext)
                    rec=json.loads(Path(str(sink)+".json").read_text());tree=json.loads(Path(str(sink)+".tree.json").read_text())
                    assert tree["exit"]==0
                    with np.load(str(sink)+".npz") as f,np.load(survey/f"results/t2cx/{case}_5_l{L}_s{s}.npz") as old:
                        dx={p:float(np.max(abs(f[p]-old[p]))/np.max(abs(old[p]))) for p in ["TE","TM"]}
                    j=dict(tag=tag,number_local_maps=len(rec["local_diagnostics"]),cpu=rec["cpu_s"],elapsed=tree["wall_s"],peak_mib=tree["tree_peak_mib"],vs_archive=dx)
                    report["jobs"].append(j);print(j,flush=True)
    (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
