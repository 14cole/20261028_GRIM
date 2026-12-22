# setup.sh WORKDIR (new, empty)   run from a clone that has 9031e3af; builds WORKDIR/base (stock) and WORKDIR/trial2 (final candidate);
# the scripts also expect a Python with numpy and scipy at WORKDIR/venv
set -e
here=$(cd "$(dirname "$0")/.." && pwd); top=$(git rev-parse --show-toplevel); mkdir -p "$1"; cd "$1"
for a in base trial2; do mkdir "$a"; git -C "$top" archive 9031e3af:tools/GHOST | tar x -C "$a"; done
f=ghost_backend/compressed
sed -i 's/\r$//' trial2/$f/hmatrix.py   # the source file has CRLF endings, the patch has LF
(cd trial2 && patch -s -p1 < "$here/prototype/hmatrix.patch"); cp "$here/prototype/nested.py" trial2/$f/
cp "$here"/scripts/*.py "$here"/scripts/*.sh .
mkdir -p board; git -C "$top" cat-file blob 984bfd4c5610e942d1fef4c93586127c24ecd7cc > board/shapes.py   # orchestration/tools/portfolio/shapes.py, coordination branch
cp unseen.py board/
sha256sum trial2/$f/nested.py trial2/$f/hmatrix.py
