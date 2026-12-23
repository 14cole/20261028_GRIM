"""Print the file name the study will load for its compiled traversals, without building it.
libpath.py STUDY_FOLDER MAIN   (mirrors native.build: source bytes, compiler path, host name and flags)"""
import sys, hashlib, platform, tempfile, os
from pathlib import Path
sys.path.insert(0, sys.argv[2])
from ghost_backend.twod.assembly.native.build import _find_compiler
source = Path(sys.argv[1])/'native.c'; compiler = _find_compiler(os.environ.get('CC'))
flags = ['-O3', '-std=gnu99', '-fno-math-errno', '-shared', '-fPIC', '-march=native']
tag = hashlib.sha256(source.read_bytes()+' '.join([compiler, platform.node(), *flags]).encode()).hexdigest()[:16]
print(Path(tempfile.gettempdir())/'ghost_fmm_study'/('native-'+tag+'.so'))
