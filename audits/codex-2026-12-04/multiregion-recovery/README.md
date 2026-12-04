# Physical regional Dense retry check

The candidate is a closed PEC pentagon and a separate lossy magnetic dielectric rectangle in air, at 15 GHz. Scaling the pentagon retains the electrical size of the earlier 500 GHz benchmark. The rectangle changes both geometry and boundary conditions. Its epsilon is 2.4 − 0.006i and its mu is 0.42 − 0.001i. This combination gives a refractive index near one and a different impedance. Selecting it keeps the initial mesh sizes comparable to the earlier conductor case. The two contours share no vertices.

Before the field run I used request forecasts to choose 6 GiB. At 5.6 GiB both candidates were admitted. At 6 GiB only Compressed was admitted on the whole request because its 4.55 GiB estimate met the default 20% headroom while Dense's 4.98 GiB estimate did not. A distinct higher-index material was also priced on the unscaled shape to establish resource requirements, with no field solves in that screen. No solver settings, exception types or linear systems are patched, injected or changed by the observer. It logs the layouts and real matrix admissions. The public runner uses 4 worker threads, one frequency, certified Automatic and both polarizations at 180 angles.

Reproduce in this directory with NumPy, SciPy and psutil installed. Product references are commit IDs.

```sh
mkdir -p product results
git archive 1f64447 tools/GHOST | tar xf - -C product
python make.py mixed15.geo --scale 33.33333333333
OPENBLAS_NUM_THREADS=1 python scan.py product mixed15.geo --ghz 15 --budget 6 > results/mixed15_6_selection.json
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python measure.py results/mixed15_6 python observe.py cert.py "$PWD/product" "$PWD/mixed15.geo" 15 "$PWD/results/mixed15_6" --budget 6
```
