import os
from pathlib import Path
import subprocess
import sys
here=Path(__file__).resolve().parent
case=os.environ.get('TEST_CASE','funded')
fixture,budget={'funded':('seven','6'),'tight':('seven','2.58'),'certified':('airfoil','6')}[case]
first=os.environ.get('FIRST','stock')
second='candidate' if first=='stock' else 'stock'
for name in (first,second):
    subprocess.run([sys.executable,str(here/'run.py'),name,fixture,'results/'+name,budget],check=True)
subprocess.run([sys.executable,str(here/'compare.py'),'results/stock','results/candidate','results/comparison.json'],check=True)
