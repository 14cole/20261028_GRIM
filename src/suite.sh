set -eu
name=$1
for mode in standard weighted dense;do
 if test ! -f raw/"$name"-"$mode".npz;then "$P" src/audit.py "$name" "$mode";fi
done
n=$("$P" -c "import sys;sys.path.insert(0,'src');import scenes;print(scenes.spec['$name'][0])")
for f in 4 2;do
 m=$((n/f))
 if test ! -f raw/"$name"-"$m"-dense.npz;then "$P" src/audit.py "$name" dense "$m";fi
done
