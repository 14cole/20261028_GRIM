set -eu
# G points to an isolated tools/GHOST tree. P is the interpreter.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
export PYTHONPATH="$G:$PWD/src"
case $1 in
  trap) spec='trap2 36,6,30,8,24,10,12,18 3.30';;
  blob) spec='blob3 2.8,1.2,1.4,3.5,.8,2,1 3.34';;
  foil) spec='foil .95,.28,.35,.4,.6,.8 3.41';;
  even) spec='rotated80 1,1.2,.7,1.4,1.5,1.7 3.42';;
  normal) spec='trap2 36,6,30,8,24,10,12,18 7.5';;
  mini) spec='blob3 1.5,1.4,1.35,1.3 5.0';;
  tail) spec='trap2 44,6,7,8,9,10 3.20';;
  *) exit 2;;
esac
read scene freq budget <<< "$spec"
test ! -e "raw/$2.json"
extra=''
if [ "$1" = even ];then extra=size=85;fi
if [ "${4:-}" = dense ];then extra="$extra method=dense rhs=off";fi
"$P" -B src/run.py "$scene" "$2" "$freq" "$budget" "$3" "${5:-4}" $extra
