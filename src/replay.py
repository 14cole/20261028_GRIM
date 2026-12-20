"""G and CANDIDATE are separate tools/GHOST directories. No solutions leave scratch."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,os
src=Path(__file__).resolve().parent
for case in sys.argv[1:]:
    with TemporaryDirectory() as tmp:
        for root,file in ((os.environ['CANDIDATE'],'auditrun.py'),(os.environ['G'],'validate.py')):
            env=dict(os.environ,CAPTURE=tmp,G=root,PYTHONPATH=root+os.pathsep+str(src))
            subprocess.run([sys.executable,'-B',str(src/file),case],env=env,check=True)
