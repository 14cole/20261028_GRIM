"""Run from fresh review dir with the guide, tests and docs sealed first.
Only create disposable test copies, alongside the original tools under src.
"""
import os,subprocess,sys,shutil,tempfile
from pathlib import Path
faults={
'A':('compute','GHZ_TO_HZ = 1.0e9','GHZ_TO_HZ = 2.0e9'),
'B':('io','{zi:.17g}','{-zi:.17g}'),
'C':('compute','1.0 + 2.0 * s','1.0 + 1.0 * s'),
'D':('inverse_kernel','return 10.0 * np.log10','return 20.0 * np.log10'),
'E':('thickness_envelopes','index=cases[first]','index=cases[first]*0'),
'F':('s_parameters','d = setup.thickness_m','d = 2*setup.thickness_m'),
'G':('table_conversion','"GHz": ("frequency", 1e9)','"GHz": ("frequency", 2e9)'),
'H':('ui','t_m = layer.thickness_in * INCH_TO_M','t_m = layer.thickness_in * .001')}
def detects(key,s):
    lines=s.splitlines()
    select=lambda label:next(row for row in lines if row.startswith(label))
    if key in ['A','C']:return 'FAIL ' in s
    if key=='B':return float(select('loss ').split()[3])>.01
    if key=='D':return float(select('Worst-corner').split('max error ')[1].split()[0])>1e-4
    if key=='E':return max(float(row.split()[2]) for row in lines if row.startswith(('min ','max ')))>1e-4
    if key=='F':return float(select('0 0.002 0 ').split()[4])>1e-5
    if key=='G':return 'freq_ghz=[16.0, 24.0]' in s
    if key=='H':return float(select('window 0.08').split()[-1])>1e-6
def run(key,root):
    env=dict(os.environ,BUILD=str(root))
    r=subprocess.run([sys.executable,'-u','compare.py',key],env=env,capture_output=True,text=True,timeout=110)
    print(r.stdout.splitlines()[0],flush=True)
    Path('out',key+('-baseline' if root=='src' else '-fault')).write_text(r.stdout+r.stderr)
    if r.returncode and key!='G':raise RuntimeError(r.stderr[-500:])
    return detects(key,r.stdout)
for key in sys.argv[1:] or faults:
    module,old,new=faults[key]
    assert not run(key,'src')
    with tempfile.TemporaryDirectory(dir='src',prefix='fault-') as tmp:
        tree=Path(tmp)/'tools/FREDDY'
        shutil.copytree('src/tools/FREDDY',tree,ignore=shutil.ignore_patterns('tests','guide.py','*.md','*orchestration*'))
        path=tree/'ibc'/(module+'.py')
        content=path.read_text()
        assert old in content
        path.write_text(content.replace(old,new,1))
        hit=run(key,tmp)
        print(key,'DETECTED' if hit else 'MISSED',flush=True)
        assert hit
    if key=='G':run(key,'src')
