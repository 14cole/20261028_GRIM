set -eu
for mode in base joint dual together dense;do "$P" -B extension.py fansmall "$mode";done
for mode in together base;do "$P" -B extension.py fan "$mode";done
