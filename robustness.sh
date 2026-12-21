set -eu
for k in fancheck order2; do
    if [ "$k" = fancheck ];then
       tags='base_0_1 together_0_1 together_0_2 together_1_2 together_2_1 together_3_1'
    else
       tags='base_0_1 dual_0_1 together_0_1'
    fi
    for a in $tags dense_0_1; do
        "$P" -B transfer_checks.py "$k" "$a"
    done
done
