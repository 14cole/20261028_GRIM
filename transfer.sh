set -eu
for k in "$@";do
    bash packet.sh "$k" compared old:0 pow:0
done
