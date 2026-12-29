"""Run the first archive in fresh scratch directories. No writes to the snapshot."""
import os,shutil,sys,tempfile,subprocess,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path.cwd()
tree=root/'src'
tasks=['B handoff angles','G H','A C search edge D E sensitivity F cutoff limits','radii exceedances confirm_radii','fibers boxes witness dielectric acceptance diagonals','pages switch drift additional verification docs corners wording timing']
def scratch(name):
    folder=root/'out'/name
    shutil.copytree(root/'first',folder)
    for sub in ['out/tmp','home/mpl']:(folder/sub).mkdir(parents=True)
    return folder
def sub(folder,args,name,env,timeout=125):
    with (folder/'out'/(name+'.txt')).open('w') as f:
        try:
            r=subprocess.run([sys.executable,'-u',*args],cwd=folder,env=env,stderr=subprocess.STDOUT,stdout=f,timeout=timeout)
            print(name,r.returncode,flush=True)
        except subprocess.TimeoutExpired:print(name,'timeout',flush=True)
def environment(folder):
    env=dict(os.environ,XDG_CONFIG_HOME=str(folder/'home'),XDG_CACHE_HOME=str(folder/'home'),MPLCONFIGDIR=str(folder/'home/mpl'),TMPDIR=str(folder/'out/tmp'),QT_QPA_PLATFORM='offscreen',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
    for k in ('PYTHONPATH','FREDDY_ROOT_PATH','BUILD'):env.pop(k,None)
    return env
def compare():
    folder=scratch('first')
    (folder/'src').symlink_to(tree)
    def series(line):
        for part in line.split():
            sub(folder,['compare.py',part],part,environment(folder))
    with ThreadPoolExecutor(3) as pool:list(pool.map(series,tasks))
if __name__=='__main__':compare()
