set -eu
for j in 1 2 3;do
    if test "$j" = 2;then list="light paired";else list="paired light";fi
    for arm in $list;do
        "$P" -I -B ../kit/measure.py "$G" ../auditKit cards "$arm" --round "$j"
    done
done
