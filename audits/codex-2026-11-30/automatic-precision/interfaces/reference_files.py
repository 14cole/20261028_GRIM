"""Regenerate and copy the independent reference families at 3 and 15 GHz."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout',type=Path); args=parser.parse_args()
root=Path(__file__).resolve().parent
families=[('junction',3,48,2),('junction',3,48,3),('junction',3,80,3)]
for scene in ['gap','thin']:
    families.extend([(scene,3,48,3),(scene,3,80,2),(scene,3,80,3)])
families.extend([('gap',15,80,2),('gap',15,80,3),('gap',15,112,3)])
for scene,f,n,p in families:
    subprocess.run(['taskset','-c',os.environ.get('CPU','2'),sys.executable,str(root/'reference_tools/run.py'),str(args.checkout.resolve()),scene,str(n),'1',str(p),'dense','0','--ghz',str(f)],check=True)
    tag=root/'reference_tools'/('results' if f==3 else f'results_{f}ghz')/f'{scene}-n{n}-r1.00-p{p}-dense-0'
    for ext in ('json','npz'):
        shutil.copyfile(Path(str(tag)+'.'+ext),root/'references'/f'{scene}-{f}-s{n}-P{p}.{ext}')
