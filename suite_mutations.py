"""Run each mutation independently in a new disposable copy of the pinned archive."""
import os,shutil,subprocess,sys,tempfile
from pathlib import Path
faults={
 'baseline':('', '', '',[]),
 'inch':('compute','INCH_TO_M = 0.0254','INCH_TO_M = 0.0245',['test_inverse_design','test_studies','test_handoff']),
 'vacuum':('compute','EPS0 = 8.854187817e-12','EPS0 = 8.854187817e-11',['test_stack_solver']),
 'phase':('s_parameters',' t*(1 - g*g)/(1 - g*g*t*t)',' -t*(1 - g*g)/(1 - g*g*t*t)',['test_material_tools.SParameterExtraction']),
 'range':('compute','NONMAGNETIC_MU_TOL = 0.02','NONMAGNETIC_MU_TOL = 0.2',['test_stack_solver']),
 'pass':('ui','"PASS" if c.worst_mean_db <= 0.0 else "MISS"','"PASS" if c.worst_mean_db >= 0.0 else "MISS"',[]),
 'warning':('ui','if display["normal_incidence_only"] else ""','if False else ""',['test_recipe_search','test_particle_shape','test_changed_setup']),
 'refinement':('impedance_rows','PROBES = 7','PROBES = 1',['test_handoff'])}
for key in sys.argv[1:] or faults:
    module,old,new,tests=faults[key]
    with tempfile.TemporaryDirectory(dir='src',prefix='open-review-') as temp:
        root=Path(temp)/'tools/FREDDY'
        shutil.copytree('src/open/tools/FREDDY',root)
        shutil.copytree('src/open/tools/GHOST',root.parent/'GHOST')
        if module:
            path=root/'ibc'/(module+'.py')
            src=path.read_text()
            assert old in src
            path.write_text(src.replace(old,new,1))
        args=['discover','-s','tests','-v'] if not tests else ['-v',*tests]
        env=dict(os.environ,PYTHONPATH=str((root/'tests').resolve()),TMPDIR=str(Path('out/tmp').resolve()))
        with open('out/suite-'+key,'w') as out:
            p=subprocess.run([sys.executable,'-c','from ibc import compute;print(compute.__file__,flush=True);import unittest;unittest.main(module=None)',*args],env=env,cwd=root,stdout=out,stderr=subprocess.STDOUT,timeout=360)
        print(key,p.returncode,[line for line in Path('out/suite-'+key).read_text().splitlines() if line.startswith(('Ran ','FAIL:','ERROR:','OK'))][:12],flush=True)
