"""Pristine source, no repair code, one predetermined holdout stream."""
from types import SimpleNamespace
from pathlib import Path
import sys
from ghost_backend.compressed import hmatrix as hm
import sample
def original(lib,rule,seed):
    if seed:lib.secrets=SimpleNamespace(randbits=lambda n:seed)
    return []
sample.install=original
arm,seed,ref=sys.argv[1:]
sample.run('272,24,petal,1.2,'+seed+',1,1,auto',arm,'audit','unmodified',ref,'34')
