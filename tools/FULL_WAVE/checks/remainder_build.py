"""Recreate the prototype and test ordinary CPU instructions independently."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from native import build


HERE = Path(__file__).resolve().parent
BASE = '1a37856:tools/FULL_WAVE/native/'


def compile_text(folder):
    """Return the complete executable code of the ordinary surface object."""
    target = build.TARGETS['linux'][0]
    cmd = ['zig','cc','-target',target,'-march=x86_64','-std=c11','-O3',
           '-ffp-contract=off','-fno-math-errno','-fPIC','-Wall','-Wextra',
           '-Werror','-g0','-c','fields.c','-o','ordinary.o']
    subprocess.run(cmd,cwd=folder,check=True)
    subprocess.run(['objcopy','-O','binary','--only-section=.text',
                    'ordinary.o','ordinary.text'],cwd=folder,check=True)
    return (folder/'ordinary.text').read_bytes()


def previous(folder):
    names = subprocess.check_output(['git','ls-tree','--full-tree','--name-only',BASE],text=True).splitlines()
    for name in names:
        if name.endswith(('.c','.h')):
            (folder/name).write_bytes(subprocess.check_output(['git','show',BASE+name]))


def compare(current):
    with TemporaryDirectory() as tmp:
        site = Path(tmp)
        previous(site)
        old = compile_text(site)
        for name in ['fields.c','integrals.h']:
            shutil.copyfile(current/name,site/name)
        new = compile_text(site)
    return dict(ordinary_bytes=len(old),modified_bytes=len(new),same=old==new,
                ordinary=sha256(old).hexdigest(),modified=sha256(new).hexdigest())


def combined(output):
    """Reconstruct the pre-specialization timing candidate using a scratch copy."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)/'native'
        folder.mkdir()
        previous(folder)
        subprocess.run(['git','apply','--unidiff-zero',str(HERE/'remainder_branch.patch')],
                       cwd=tmp,check=True)
        source,exports = build.ROOT,build.EXPORTS
        try:
            build.ROOT = folder
            # This historical kernel predates the static polarization module.
            build.EXPORTS = [key for key in exports if not key.startswith('fw_mean_')]
            output.mkdir(parents=True,exist_ok=True)
            path = build.build(['zig'],'linux',output.resolve())
            return dict(combined=build.digest(path))
        finally:
            build.ROOT,build.EXPORTS = source,exports


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--current',type=Path,default=Path('native'))
    parser.add_argument('--combined',action='store_true')
    args = parser.parse_args()
    assert subprocess.check_output(['zig','version'],text=True).strip()=='0.13.0'
    record = combined(Path('scratch/remainder/lib')) if args.combined else compare(args.current)
    print(json.dumps(record))
