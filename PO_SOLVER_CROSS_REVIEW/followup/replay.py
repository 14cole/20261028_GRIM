"""Fast, offline recomputation of tables and checks without running GRIM or native code."""
import csv,shutil,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
dirs=['maxwell','sweep','integrity','compare','coat']
with tempfile.TemporaryDirectory() as tmp:
 dst=Path(tmp)
 for module in dirs:
  shutil.copytree(here/module,dst/module,ignore=shutil.ignore_patterns('.*','*.so','__pycache__'))
 def run(mod,*tasks):
  for script in tasks:
   answer=subprocess.run([sys.executable,'-B',script+'.py'],cwd=dst/mod,check=True,stdout=subprocess.PIPE,text=True)
   print(mod,script,'passed',answer.stdout.splitlines()[-1] if answer.stdout else '')
 run('maxwell','fields','metrics','diagnostic','agreement','water_tables','deep_checks','precise','pair_check','viewer','validate')
 if shutil.which('node'):subprocess.run(['node','check.js'],cwd=dst/'maxwell',check=True)
 run('sweep','report','checks')
 run('integrity','summarize')
 run('compare','test')
 for mod in dirs:
  changes=[]
  for a in (here/mod).glob('*.csv'):
   b=dst/mod/a.name
   if a.read_bytes()!=b.read_bytes():changes.append(a.name)
  if changes:print('Rounding or other differences from supplied CSV files in',mod,changes)
  else:print(mod,'no differences in regenerated tables')
 assert (dst/'maxwell/Look_review.html').read_bytes()==(here/'maxwell/Look_review.html').read_bytes()
 for dataset,n in [('plates',5280),('tilt',960),('zero',630)]:
  with open(dst/('coat/'+dataset+'.csv')) as h:rows=list(csv.DictReader(h))
  assert len(rows)==n
  for r in rows:
   for label in (['old','new'] if dataset=='zero' else ['csv','stack']):
    d=float(r[label+'_dBsm'])-float(r['ref_dBsm' if dataset=='zero' else 'reference_dBsm'])
    assert abs(d-float(r[label+'_error_dB']))<1e-8
    assert int(r[label+('_gt3' if dataset=='zero' else '_over3')])==int(abs(d)>3)
 print('Checked 6,870 coating records. Finished offline replay.')
