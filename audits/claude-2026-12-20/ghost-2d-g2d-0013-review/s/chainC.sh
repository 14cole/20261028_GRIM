cd $S/r33
while pgrep -f s/chainB.sh >/dev/null; do sleep 5; done
for c in ferrite_1400_360 ferrite_1400_720 ferrite_1400_1440 gap_1130_864 gap_1130_432 gap_1130_1728; do python3 -B s/den.py $S/r32/t/base ev/scripts e $c; done
for c in ferrite_1400_720 gap_1130_864 ferrite_1400_360 gap_1130_432 mag_1100_640; do python3 -B s/den.py $S/r32/t/base ev/scripts e $c dual=1; done
python3 -B s/den.py $S/r32/t/base ev/scripts e ferrite_1400_2144 exact=1
python3 -B s/den.py $S/r32/t/base ev/scripts e speck_730_2560 exact=1
