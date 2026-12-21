set -eu
work=$(mktemp -d)
t="$D"
mkdir "$work"/{ref,copy}
cp -r "$X" "$work/copy/g"
cd "$work/copy";"$P" -B "$t/harden.py" "$work/copy/g" 830446b58bb5d629cc7f8893da814382fc17688cb088015b21e059a8bd6347d0
cmp guard.patch "$t/guard.patch"
cd "$K"
export D="$t/metrics"
mkdir -p "$D"
trial(){
 if [ "$2" = bounded ];then source src/env.sh "$work/copy/g";else source src/env.sh "$X";fi
 "$P" -B "$t/benchmark.py" "$1" "$2" "$3" "$work/ref"
}
if [ "${PART:-all}" != time ];then
trial auditD dense 0
trial auditclean bounded 0
trial auditlate bounded 2
trial auditDbi dense 0
trial auditfirstbi bounded 1
trial auditcleanbi bounded 0
fi
if [ "${PART:-all}" = audit ];then exit 0;fi
for rep in 1 2; do
 arms="original bounded"
 if [ "$rep" = 2 ];then arms="bounded original";fi
 for trigger in 0 2;do
    for arm in $arms;do trial run-"$arm"-"$trigger"-"$rep" "$arm" "$trigger";done
 done
done
