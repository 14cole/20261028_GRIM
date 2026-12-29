"""Run from next to an unmodified full GRIM checkout named lab at a3a89518.
Each process gets a disposable private copy and exactly one edit (or baseline).
Logs stay under scripts/out2. Requires the review virtual environment."""
import concurrent.futures, pathlib, tempfile, os, shutil, subprocess, sys, re
from pathlib import Path
base=Path('lab').resolve()
logs=Path(__file__).resolve().parent/'out2'
logs.mkdir(exist_ok=True)
changes={
'sign':('reports/report.py','axes.set_theta_direction(-1)','axes.set_theta_direction(1)'),
'unit':('reports/plot_data.py','"MHz": 1.0e6','"MHz": 1.0e3'),
'index':('reports/plot_data.py','frequency_index = int(frequency_indices[panel_index])','frequency_index = int(frequency_indices[0])'),
'edge':('reports/statistics.py','(placed < stop + reach)','(placed <= stop + margin)'),
'percentile':('reports/statistics.py','percentile=float(percentile), interpolate=False','percentile=50., interpolate=False'),
'order':('reports/statistics.py','series=tuple(series), x_limits=limits','series=tuple(reversed(series)), x_limits=limits'),
'notice':('reports/workspace.py','self._last_plan_warnings += azimuth_coverage_warnings(datasets)','self._last_plan_warnings += ()'),
'mark':('plotting/modes/waterfall_mode.py','self._mark_datasets(mesh, ds)','pass'),
'shared_rank':('plotting/sweep_analysis.py','(config["percentile"],))[0]','(100.,))[0]'),
'threshold':('reports/statistics.py','"steps-pre" if kind == "exceedance"','"steps-post" if kind == "exceedance"'),
'warning':('reports/statistics.py','if not partial:', 'if True:'),
'blank':('reports/deck.py','for dataset_id, name, grid in self.sources','for dataset_id, name, grid in ()'),
}
def run(name):
    with tempfile.TemporaryDirectory(dir=logs) as temp:
        root=Path(temp)/'copy'
        shutil.copytree(base,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
        if name!='baseline':
            rel,a,b=changes[name]
            path=root/'GRIM_Backend'/rel
            data=path.read_bytes()
            assert a.encode() in data,name
            path.write_bytes(data.replace(a.encode(),b.encode(),1))
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONDONTWRITEBYTECODE='1',TMPDIR=temp,
                 XDG_CONFIG_HOME=temp,MPLCONFIGDIR=temp,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        cmd=[sys.executable,'-m','unittest','discover','-s','GRIM_Backend/tests','-p','test_ppt_*.py','-v']
        log=logs/(name+'.log')
        with log.open('w') as f:
            r=subprocess.run(cmd,env=env,cwd=root,stdout=f,stderr=f)
        s=log.read_text()
        print(name,r.returncode,sorted(set(re.findall(r'^(?:ERROR|FAIL): (\w+)',s,re.M))),re.findall('Ran .*',s)[-1:],s[-100:],flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.getenv('WORKERS',3))) as pool:
        list(pool.map(run,sys.argv[1:] or ['baseline',*changes]))
