cd $S/r33
for c in mag_1100_320 mag_1100_640 mag_1100_1280; do python3 -B s/den.py $S/r32/t/base ev/scripts e $c; done
python3 -B s/den.py $S/r32/t/base ev/scripts e mag_1100_640 f=0.8
python3 -B s/den.py $S/r32/t/base ev/scripts e mag_1100_320 f=0.8
python3 -B s/den.py $S/r32/t/base ev/scripts e petal_850_640 exact=1
python3 -B s/den.py $S/r32/t/base ev/scripts e petal_850_704 exact=1
python3 -B s/den.py $S/r32/t/base ev/scripts e mag_1100_2560
