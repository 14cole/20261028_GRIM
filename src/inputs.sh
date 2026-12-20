set -eu
# Required layout under S is in REPLAY.md.
for a in 'base main,serial' 'test test' 'fund fund' 'together together' 'final final';do
 read name tags <<< "$a"
 g=$S/$name
 if [ "$name" = base ];then g="$BASE";fi
 G="$g" PYTHONPATH="$g:$PWD/src" "$P" -B src/inputs.py "$tags"
done
