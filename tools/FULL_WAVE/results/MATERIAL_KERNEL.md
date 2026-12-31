# Two-current integration profile

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread. Compare fixed spatial strips on the 13,272-unknown survey discretization. Scale free-space frequency so all three media have the same magnitude of internal wavenumber. The coarse and fine quadrature tests use different strip widths. A stage changes neither the triangle mesh nor the quadrature order.

The baseline pairs real waves and uses scalar libm for complex propagation. The paired stage evaluates passive decay and its gradient in pairs. The affine stage additionally shares constant and linear terms across source edges. The error is the maximum relative Frobenius difference from the all-scalar strip. Peak MiB includes reference arrays and differencing. Time is the median assembly interval in alternating order. No other solver job was active.

| High order | Rows | Medium | Kernel | Repeats | s | MiB | Speedup | Relative error |
|:---|---:|:---|:---|---:|---:|---:|---:|---:|
| no | 128 | air | baseline | 4 | 0.4813 | 155.6 | 1.000× | 3.56e-15 |
| no | 128 | air | paired | 4 | 0.5169 | 155.6 | 0.931× | 3.56e-15 |
| no | 128 | air | affine | 4 | 0.4839 | 155.6 | 0.995× | 3.56e-15 |
| no | 128 | coating | baseline | 4 | 0.6674 | 155.6 | 1.000× | 0 |
| no | 128 | coating | paired | 4 | 0.5397 | 155.6 | 1.237× | 5.14e-15 |
| no | 128 | coating | affine | 4 | 0.5245 | 155.6 | 1.273× | 5.14e-15 |
| no | 128 | absorber | baseline | 4 | 0.6179 | 155.6 | 1.000× | 0 |
| no | 128 | absorber | paired | 4 | 0.6074 | 155.6 | 1.017× | 2.74e-15 |
| no | 128 | absorber | affine | 4 | 0.5348 | 155.6 | 1.155× | 2.74e-15 |
| yes | 56 | air | baseline | 4 | 0.8377 | 104.4 | 1.000× | 2.47e-15 |
| yes | 56 | air | paired | 4 | 0.8580 | 104.4 | 0.976× | 2.47e-15 |
| yes | 56 | air | affine | 4 | 0.8729 | 104.4 | 0.960× | 2.47e-15 |
| yes | 56 | coating | baseline | 4 | 1.1792 | 104.4 | 1.000× | 0 |
| yes | 56 | coating | paired | 4 | 0.8686 | 104.4 | 1.358× | 3.44e-15 |
| yes | 56 | coating | affine | 4 | 0.9059 | 104.4 | 1.302× | 3.45e-15 |
| yes | 56 | absorber | baseline | 4 | 1.0534 | 104.4 | 1.000× | 0 |
| yes | 56 | absorber | paired | 4 | 0.9161 | 104.4 | 1.150× | 9.19e-16 |
| yes | 56 | absorber | affine | 4 | 0.7706 | 104.4 | 1.367× | 9.23e-16 |

The production setting keeps the original real-wave rule. In lossy media it uses the affine stage at standard order and the paired stage at high order. The additional affine work at high order had opposite effects in the two materials. For reproducibility set the thread limits to one and run

~~~text
python -m checks.kernel_pair --count 64 --repeats 4 > results/kernel_standard.jsonl
python -m checks.kernel_pair --high --count 28 --repeats 4 > results/kernel_high.jsonl
python -m checks.kernel_report
~~~
