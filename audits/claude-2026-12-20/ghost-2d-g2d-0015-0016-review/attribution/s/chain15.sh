cd $S/r34
while pgrep -f "s/go2.py" >/dev/null; do sleep 5; done
AUDIT_ONLY=1 python3 -B s/blk.py $S/r34/t/base $S/r34/sx out/ecc2_audit circle_400_2208 3 $(for c in f41 t41 a41 f47 t47 a47 f53 t53 a53 t33 a33 a34 a32; do echo e2-$c=tr2/e2-$c; done)
python3 -B s/go2.py $S/r34/sx $S/r34/focused $S/r34/out/oval $S/r34/tr3 oval_1000_1280 ov f33:33:base,t33:33:tmhalf,a33:33:allhalf,f41:41:base,t41:41:tmhalf,a41:41:allhalf,f47:47:base,t47:47:tmhalf,a47:47:allhalf,f53:53:base,f59:59:base,f61:61:base
AUDIT_ONLY=1 python3 -B s/blk.py $S/r34/t/base $S/r34/sx out/oval_audit oval_1000_1280 3 $(for c in f33 t33 a33 f41 t41 a41 f47 t47 a47 f53 f59 f61; do echo ov-$c=tr3/ov-$c; done)
python3 -B s/cond.py $S/r34/t/base $S/r34/sx out/c_oval.jsonl 32 oval_1000_1280 circle_400_2208x
