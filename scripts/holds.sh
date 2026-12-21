set -eu
export V X P THREADS=1
test_a(){
 SHAPE=circle CORE=400 NODES=384 DEG=1 bash "$V/probe.sh" circle384 base row svd
 SHAPE=circle CORE=400 NODES=768 DEG=1 bash "$V/probe.sh" circle768 base row svd
 SHAPE=grain CORE=900 NODES=520 DEG=1 FREQ=1.13 bash "$V/probe.sh" grain900 base row svd
 SHAPE=oval CORE=400 NODES=370 DEG=2 FREQ=1.05 bash "$V/probe.sh" oval400 base row svd
}
test_b(){
 SHAPE=rotate PANELS=96 DEG=3 FREQ=1.1 bash "$V/probe.sh" rotated base row svd
 SHAPE=mag PANELS=88 DEG=3 FREQ=0.94 bash "$V/probe.sh" magnetic base row svd
 SHAPE=skew PANELS=112 DEG=2 FREQ=1.36 bash "$V/probe.sh" p2 base row svd
 SHAPE=skew PANELS=119 DEG=3 FREQ=1.0 bash "$V/probe.sh" h119 base row svd
}
test_a > "$V/a.log" 2>&1 &
a=$!
test_b > "$V/b.log" 2>&1 &
b=$!
wait $a;wait $b
