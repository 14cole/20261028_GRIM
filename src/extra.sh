set -eu
# Each mesh gets its own target directions, fitted independently on its own dense system.
printf '%s\n' "grain 736" "grain 688" "grain 800" | xargs -n2 -P3 bash src/followup.sh
