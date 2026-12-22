set -eu
"$P" phys57.py series
for k in weak stack ecc contrast100;do
    for arm in dense old pow;do
       "$P" phys57.py "$k" "$arm"
    done
done
