set -eu
for key in ecc extreme contrast100;do
    bash speed.sh "$key" '1:base scoped' '2:scoped base' '3:base scoped'
done
