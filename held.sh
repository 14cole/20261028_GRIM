set -eu
for k in lake bead lobes;do
    for seed in 0 2;do
        for mode in old pow;do
            "$P" unseen.py "$k" "$mode" "$mode$seed" "$seed"
        done
    done
    "$P" unseen.py "$k" dense refnew
    "$P" tab.py "work/$k/refnew.json"
    "$P" release.py "$k" refnew
done
