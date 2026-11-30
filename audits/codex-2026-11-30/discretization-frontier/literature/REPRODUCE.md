# Reproducing the broadband and scaling controls

Use Python 3.12, NumPy and SciPy on Linux. From this directory run the following.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for cell in 1000 500 250 125; do python broadband_slab.py "$cell" 4000 results; done
python broadband_slab.py 250 2000 results
python scale_budget.py
python verify.py
```

The first two commands perform five separate time-domain experiments. Each NPZ includes both raw time histories, sample times, tone frequencies, the analytic reflection and the computed complex reflection. The timing starts before both passes and ends after writing the compressed file, excluding Python startup. Linux process peak RSS includes imports. The CSV files describe modeled resource counts and 4,320 samples of the homogeneous-grid dispersion relation, separate from the slab runs.

The exact slab electric-field reflection coefficient at the front face is `r = r01 (1 - e^(-2 i k n d)) / (1 - r01² e^(-2 i k n d))` with `r01 = (1-n)/(1+n)`, `n=2.2`, `d=12 mm`, normal incidence and vacuum on both sides. The probe is 45 mm ahead of the front face. The measured reflection is the scattered-to-incident Fourier ratio de-embedded by `exp(+2ik × 45 mm)` using the positive-time phasor convention. Two independent propagations provide the slab and vacuum samples. The exterior grid uses 1D Courant number 1.

The 2D work estimate uses a different scheme dimension and Courant number 1/√2. The local wavenumber follows `sin²(ωΔt/2) = S² [sin²(k_num h cos θ/2) + sin²(k_num h sin θ/2)]` in vacuum. The dispersion and cell-step counts are independent of the one-dimensional slab results.
