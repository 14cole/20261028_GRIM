cd $S/r35
F=$S/r34/focused; B=$S/r35/t/base
c=oval_1000_1280
python3 -B $S/r35/s/go4.py $S/r35/sx $F $S/r35/out/$c $S/r35/tr $c $c s61k0:61:0,s61k12:61:12,s33k0:33:0,s33k12:33:12,s61k4:61:4,s61k12all:61:12:all
AUDIT_ONLY=1 python3 -B $S/r35/s/blk.py $B $S/r35/sx $S/r35/out/${c}_audit $c 3 $(cd $S/r35/tr; for t in $c-*; do echo $t=$S/r35/tr/$t; done)
c=circle_400_2208
python3 -B $S/r35/s/go4.py $S/r35/sx $F $S/r35/out/$c $S/r35/tr $c $c s33k0:33:0,s33k12:33:12,s41k0:41:0,s41k12:41:12,s32k0:32:0,s32k12:32:12,s34k12:34:12,s36k12:36:12,s33k12all:33:12:all
AUDIT_ONLY=1 python3 -B $S/r35/s/blk.py $B $S/r35/sx $S/r35/out/${c}_audit $c 3 $(cd $S/r35/tr; for t in $c-*; do echo $t=$S/r35/tr/$t; done)
