set -eu
work=$(mktemp -d)
for i in 0 10;do
    for j in 1 2;do
        if [ "$j" = 1 ];then order='base fix';else order='fix base';fi
        for variant in $order;do
            if [ "$variant" = base ];then source src/env.sh "$Q";else source src/env.sh "$X";fi
            "$P" -B src/version.py "vt$i-$j$variant" "$work" 4 27 auto "$i" 0
        done
    done
done
