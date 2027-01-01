# Exchange of the electric and magnetic fields on impedance walls

In air write h = η₀ H, R u = n × u and z = Z/η₀ in a local right-handed tangent frame. With exp(+jωt), the rotation E′ = h, h′ = −E sends the opaque wall Eₜ = z R h to a new one with z′ = −R z⁻¹ R. For scalars this is 1/z. Directions in GRIM point outwards, giving opposite signs for incident and outgoing magnetic fields in a fixed V,H frame. The transformed field in VV, HH, VH, HV order must therefore be (−HH, −VV, HV, VH). This is an identity on complex amplitudes, including the origin phase, at each look. It allows backscatter on an asymmetric body even for z = 1.

Use the [integrated tensor load](../fullwave/trace_law.py) for the three trials. Ordinary sets the auxiliary zᵢ to z + 0.25 ‖z‖F I / √2. Average keeps half that local matrix and adds half the transformed one evaluated at z′. For blocks (A, B, Bᵀ, D) the transformation is (−D, Bᵀ, B, −A). Add these **before** factoring the full system. Resistive takes zᵢ = √|det z| I, a positive scalar. It inverts under exchange. Each construction leaves the same exterior boundary condition at the continuum level. Both alternatives should preserve the exchange exactly on a common mesh with identical spaces for electric and magnetic currents. The identity alone cannot establish physical accuracy.

Test the two impedances in separate solves, except at the self-dual null and cube. Use the maximum discrepancy after exchanging the second solution, in meters and relative to the larger peak. Compare the **first** solve to an independent control where available. Take one peak per problem across all polarizations. Score finite fields through −40 dB, then weaker samples. Give the number above 3 dB in each group, leakage at reference zeros in meters and the largest complex difference over peak (ΔF). Only absolute leakage applies to null. Find every finite error above 1 dB in [the angle list](wall_exchange_misses.csv) and both solutions in [the arrays](wall_exchange.npz).

Spheres have radius 0.1 m at 1.3091 GHz. Use a partial-wave series for the analytic solution. The names and normalized z values follow.

| problem | real z | imaginary z |
|---|---:|---:|
| null | 1 | 0 |
| rim | 0.992 | 0 |
| slant | 1 | 0.012 |
| loss | 0.265441873 | 0.0398162809 |
| mild | 0.0663604682 | 0.132720936 |
| pole | 0.00265441873 | 0.822869806 |
| hard | -0 | -0.65 |

For opaque, inductive and capacitive use the sharp cylinder and the independent [GHOST controls](ghost_control.jsonl) at 1.4 GHz. The translated rectangular box tests at 0.8 GHz have no independent control. Cube is its matched wall, pair a uniform complex wall, tensor three pairs of anisotropic faces and radial a smooth positional variation. Bi fixes the transmitter at 28°, −10°. All other runs are monostatic. See [the definitions](../checks/wall_duality.py).

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker and one BLAS thread per case, shared four-core quota. Double precision, no interior probes. The first group uses standard quadrature and a reduced minimum of 700 on spheres and 192 on boxes. Cylinders retain the default resolution. Stock and fine omit the minimum override. A fresh process per row. Totals span both solves if present. Report process peak RSS, the worst relative residual and how many solves issued alerts. Differences in CPU time include changes in host load.

## Reduced resolution on spheres and boxes

| problem | load | duality m | relative | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| null | ordinary | 0.0001746 | – | – | – | – | – | 0.00012767 | – |
| null | average | 1.527e-16 | – | – | – | – | – | 0.0001226 | – |
| null | resistive | 1.824e-16 | – | – | – | – | – | 0.0001226 | – |
| null | installed | 1.832e-16 | – | – | – | – | – | 0.0001226 | – |
| null | integrated | 1.525e-16 | – | – | – | – | – | 0.0001226 | – |
| rim | ordinary | 0.0001746 | 0.6254 | 28.472 | 5.0266 | – | 40/0 | 0.00012252 | 0.8081 |
| rim | average | 1.881e-16 | 7.613e-13 | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | resistive | 2.254e-16 | 9.125e-13 | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | installed | 2.002e-16 | 8.105e-13 | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | integrated | 1.84e-16 | 7.448e-13 | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| slant | ordinary | 0.0001746 | 0.5092 | 15.972 | 3.3255 | – | 7/0 | 0.00012256 | 0.52405 |
| slant | average | 2.587e-16 | 9.058e-13 | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| slant | resistive | 1.913e-16 | 6.671e-13 | 66.667 | 2.4896 | – | 0/0 | 0.00012261 | 0.52424 |
| slant | installed | 2.59e-16 | 9.071e-13 | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| slant | integrated | 2.329e-16 | 8.155e-13 | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| loss | ordinary | 9.123e-05 | 0.00414 | 100.000 | 0.15086 | – | 0/0 | 0.00019488 | 0.046169 |
| loss | average | 2.485e-16 | 1.129e-14 | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| loss | resistive | 2.082e-16 | 9.452e-15 | 100.000 | 0.14655 | – | 0/0 | 0.00020183 | 0.047532 |
| loss | installed | 1.981e-16 | 9.002e-15 | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| loss | integrated | 2.464e-16 | 1.119e-14 | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| mild | ordinary | 6.515e-05 | 0.00189 | 100.000 | 0.37067 | – | 0/0 | 0.00040829 | 0.051436 |
| mild | average | 1.766e-16 | 5.126e-15 | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| mild | resistive | 1.705e-16 | 4.932e-15 | 100.000 | 0.40726 | – | 0/0 | 0.00041114 | 0.05268 |
| mild | installed | 1.954e-16 | 5.672e-15 | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| mild | integrated | 2.036e-16 | 5.91e-15 | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| pole | ordinary | 0.001075 | 0.01183 | 58.333 | 1.1781 | – | 0/0 | 0.00065549 | 0.12729 |
| pole | average | 3.494e-16 | 3.861e-15 | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| pole | resistive | 2.576e-16 | 3.409e-15 | 0.000 | 2.7566 | – | 0/0 | 0.00087006 | 0.31173 |
| pole | installed | 2.98e-16 | 3.293e-15 | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| pole | integrated | 4.273e-16 | 4.722e-15 | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| hard | ordinary | 0.002927 | 0.09072 | 26.389 | 1.8804 | – | 0/0 | 0.00075105 | 0.56227 |
| hard | average | 2.794e-16 | 8.911e-15 | 76.389 | 1.458 | – | 0/0 | 0.00072297 | 0.535 |
| hard | resistive | 2.684e-16 | 5.271e-15 | 0.000 | 4.115 | – | 144/0 | 0.00079399 | 0.87413 |
| hard | installed | 2.795e-16 | 9.153e-15 | 27.083 | 1.7033 | – | 0/0 | 0.0011652 | 0.45473 |
| hard | integrated | 2.755e-16 | 9.021e-15 | 27.083 | 1.7033 | – | 0/0 | 0.0011652 | 0.45473 |
| opaque | ordinary | 2.082e-05 | 0.0004096 | 100.000 | 0.104 | – | 0/0 | 3.6845e-06 | 0.003575 |
| opaque | average | 1.451e-16 | 2.856e-15 | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| opaque | resistive | 1.315e-16 | 2.587e-15 | 100.000 | 0.11615 | – | 0/0 | 3.7298e-06 | 0.0040046 |
| opaque | installed | 1.417e-16 | 2.787e-15 | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| opaque | integrated | 1.075e-16 | 2.115e-15 | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| inductive | ordinary | 4.227e-05 | 0.0005002 | 100.000 | 0.15231 | – | 0/0 | 8.0971e-06 | 0.013019 |
| inductive | average | 3.061e-16 | 3.623e-15 | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| inductive | resistive | 4.194e-16 | 5e-15 | 100.000 | 0.56567 | – | 0/0 | 9.1084e-06 | 0.019478 |
| inductive | installed | 3.421e-16 | 4.049e-15 | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| inductive | integrated | 2.722e-16 | 3.222e-15 | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| capacitive | ordinary | 0.0001722 | 0.00226 | 100.000 | 0.87662 | – | 0/0 | 1.1779e-05 | 0.022237 |
| capacitive | average | 2.916e-16 | 3.829e-15 | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |
| capacitive | resistive | 3.382e-16 | 4.47e-15 | 97.260 | 1.6122 | – | 0/0 | 8.6582e-06 | 0.053402 |
| capacitive | installed | 4.759e-16 | 6.251e-15 | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |
| capacitive | integrated | 3.204e-16 | 4.208e-15 | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |
| cube | ordinary | 5.603e-05 | 0.006615 | – | – | – | – | – | – |
| cube | average | 2.651e-17 | 3.132e-15 | – | – | – | – | – | – |
| cube | resistive | 2.877e-17 | 3.399e-15 | – | – | – | – | – | – |
| cube | installed | 2.858e-17 | 3.377e-15 | – | – | – | – | – | – |
| cube | integrated | 3.1e-17 | 3.662e-15 | – | – | – | – | – | – |
| cube bi | ordinary | 4.94e-05 | 0.001329 | – | – | – | – | – | – |
| cube bi | average | 2.481e-17 | 6.674e-16 | – | – | – | – | – | – |
| cube bi | resistive | 2.435e-17 | 6.55e-16 | – | – | – | – | – | – |
| cube bi | installed | 1.473e-17 | 3.962e-16 | – | – | – | – | – | – |
| cube bi | integrated | 2.777e-17 | 7.471e-16 | – | – | – | – | – | – |
| pair | ordinary | 7.691e-05 | 0.001662 | – | – | – | – | – | – |
| pair | average | 7.152e-17 | 1.546e-15 | – | – | – | – | – | – |
| pair | resistive | 6.941e-17 | 1.507e-15 | – | – | – | – | – | – |
| pair | installed | 7.912e-17 | 1.71e-15 | – | – | – | – | – | – |
| pair | integrated | 7.098e-17 | 1.534e-15 | – | – | – | – | – | – |
| pair bi | ordinary | 6.96e-05 | 0.001435 | – | – | – | – | – | – |
| pair bi | average | 4.389e-17 | 9.049e-16 | – | – | – | – | – | – |
| pair bi | resistive | 8.166e-17 | 1.689e-15 | – | – | – | – | – | – |
| pair bi | installed | 4.309e-17 | 8.885e-16 | – | – | – | – | – | – |
| pair bi | integrated | 5.135e-17 | 1.059e-15 | – | – | – | – | – | – |
| tensor | ordinary | 7.427e-05 | 0.002974 | – | – | – | – | – | – |
| tensor | average | 5.188e-17 | 2.08e-15 | – | – | – | – | – | – |
| tensor | resistive | 5.136e-17 | 2.058e-15 | – | – | – | – | – | – |
| tensor | installed | 5.188e-17 | 2.08e-15 | – | – | – | – | – | – |
| tensor | integrated | 5.188e-17 | 2.08e-15 | – | – | – | – | – | – |
| tensor bi | ordinary | 8.09e-05 | 0.002234 | – | – | – | – | – | – |
| tensor bi | average | 2.851e-17 | 7.872e-16 | – | – | – | – | – | – |
| tensor bi | resistive | 3.487e-17 | 9.627e-16 | – | – | – | – | – | – |
| tensor bi | installed | 2.851e-17 | 7.872e-16 | – | – | – | – | – | – |
| tensor bi | integrated | 2.851e-17 | 7.872e-16 | – | – | – | – | – | – |
| radial | ordinary | 6.189e-05 | 0.003462 | – | – | – | – | – | – |
| radial | average | 6.255e-17 | 3.501e-15 | – | – | – | – | – | – |
| radial | resistive | 6.397e-17 | 3.588e-15 | – | – | – | – | – | – |
| radial | installed | 6.255e-17 | 3.501e-15 | – | – | – | – | – | – |
| radial | integrated | 6.109e-17 | 3.419e-15 | – | – | – | – | – | – |
| radial bi | ordinary | 5.405e-05 | 0.001412 | – | – | – | – | – | – |
| radial bi | average | 2.781e-17 | 7.265e-16 | – | – | – | – | – | – |
| radial bi | resistive | 1.552e-17 | 4.054e-16 | – | – | – | – | – | – |
| radial bi | installed | 2.781e-17 | 7.265e-16 | – | – | – | – | – | – |
| radial bi | integrated | 2.797e-17 | 7.307e-16 | – | – | – | – | – | – |

Exchange the physical control to check every sample from the second solve. In the angle list these samples have an inverse suffix.

| inverse problem | load | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|
| rim | ordinary | 34.722 | 12.521 | – | 40/0 | 0.00012266 | 0.82491 |
| rim | average | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | resistive | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | installed | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| rim | integrated | 18.750 | 7.4556 | – | 33/0 | 0.0001226 | 0.78315 |
| slant | ordinary | 21.528 | 6.0962 | – | 49/0 | 0.00012263 | 0.58724 |
| slant | average | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| slant | resistive | 66.667 | 2.4896 | – | 0/0 | 0.00012261 | 0.52424 |
| slant | installed | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| slant | integrated | 66.667 | 2.5259 | – | 0/0 | 0.0001226 | 0.52422 |
| loss | ordinary | 100.000 | 0.15914 | – | 0/0 | 0.00020545 | 0.04724 |
| loss | average | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| loss | resistive | 100.000 | 0.14655 | – | 0/0 | 0.00020183 | 0.047532 |
| loss | installed | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| loss | integrated | 100.000 | 0.14594 | – | 0/0 | 0.00020005 | 0.046673 |
| mild | ordinary | 100.000 | 0.38373 | – | 0/0 | 0.00041599 | 0.05323 |
| mild | average | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| mild | resistive | 100.000 | 0.40726 | – | 0/0 | 0.00041114 | 0.05268 |
| mild | installed | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| mild | integrated | 100.000 | 0.37721 | – | 0/0 | 0.00041213 | 0.052335 |
| pole | ordinary | 23.611 | 1.252 | – | 0/0 | 0.00068284 | 0.13539 |
| pole | average | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| pole | resistive | 0.000 | 2.7566 | – | 0/0 | 0.00087006 | 0.31173 |
| pole | installed | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| pole | integrated | 40.972 | 1.2149 | – | 0/0 | 0.00066584 | 0.1313 |
| hard | ordinary | 97.222 | 1.0566 | – | 0/0 | 0.00069897 | 0.51695 |
| hard | average | 76.389 | 1.458 | – | 0/0 | 0.00072297 | 0.535 |
| hard | resistive | 0.000 | 4.115 | – | 144/0 | 0.00079399 | 0.87413 |
| hard | installed | 27.083 | 1.7033 | – | 0/0 | 0.0011652 | 0.45473 |
| hard | integrated | 27.083 | 1.7033 | – | 0/0 | 0.0011652 | 0.45473 |
| opaque | ordinary | 100.000 | 0.11453 | – | 0/0 | 3.74e-06 | 0.0038173 |
| opaque | average | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| opaque | resistive | 100.000 | 0.11615 | – | 0/0 | 3.7298e-06 | 0.0040046 |
| opaque | installed | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| opaque | integrated | 100.000 | 0.10915 | – | 0/0 | 3.7128e-06 | 0.0036926 |
| inductive | ordinary | 100.000 | 0.15716 | – | 0/0 | 8.1223e-06 | 0.013506 |
| inductive | average | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| inductive | resistive | 100.000 | 0.56567 | – | 0/0 | 9.1084e-06 | 0.019478 |
| inductive | installed | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| inductive | integrated | 100.000 | 0.15474 | – | 0/0 | 8.1097e-06 | 0.013261 |
| capacitive | ordinary | 100.000 | 0.81314 | – | 0/0 | 1.1796e-05 | 0.020491 |
| capacitive | average | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |
| capacitive | resistive | 97.260 | 1.6122 | – | 0/0 | 8.6582e-06 | 0.053402 |
| capacitive | installed | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |
| capacitive | integrated | 100.000 | 0.84426 | – | 0/0 | 1.1786e-05 | 0.02134 |

| problem | load | currents | sectors | wall s | CPU s | peak MiB | residual | alerts |
|---|---|---|---|---:|---:|---:|---:|---:|
| null | ordinary | 1,872 | 8 | 11.741 | 2.428 | 85.5 | 1.36e-15 | 1 |
| null | average | 1,872 | 8 | 5.563 | 2.504 | 85.3 | 2.23e-15 | 1 |
| null | resistive | 1,872 | 8 | 4.071 | 3.184 | 85.5 | 2.12e-15 | 1 |
| null | installed | 1,872 | 8 | 32.261 | 2.332 | 84.9 | 1.99e-15 | 1 |
| null | integrated | 1,872 | 8 | 11.405 | 2.725 | 85.6 | 2.13e-15 | 1 |
| rim | ordinary | 1,872/1,872 | 8/8 | 50.505 | 5.973 | 85.9 | 1.48e-15 | 2 |
| rim | average | 1,872/1,872 | 8/8 | 12.443 | 3.983 | 86.8 | 1.79e-15 | 2 |
| rim | resistive | 1,872/1,872 | 8/8 | 23.103 | 5.734 | 86.7 | 1.85e-15 | 2 |
| rim | installed | 1,872/1,872 | 8/8 | 19.771 | 4.007 | 85.8 | 2e-15 | 2 |
| rim | integrated | 1,872/1,872 | 8/8 | 11.076 | 4.612 | 86.8 | 1.76e-15 | 2 |
| slant | ordinary | 1,872/1,872 | 8/8 | 63.514 | 6.375 | 87.2 | 1.57e-15 | 2 |
| slant | average | 1,872/1,872 | 8/8 | 24.191 | 5.004 | 86.4 | 1.87e-15 | 2 |
| slant | resistive | 1,872/1,872 | 8/8 | 16.511 | 4.870 | 86.4 | 2.02e-15 | 2 |
| slant | installed | 1,872/1,872 | 8/8 | 14.863 | 3.725 | 86.2 | 1.92e-15 | 2 |
| slant | integrated | 1,872/1,872 | 8/8 | 9.545 | 3.653 | 86.5 | 2.11e-15 | 2 |
| loss | ordinary | 1,872/1,872 | 8/8 | 8.267 | 3.765 | 86.7 | 3.12e-15 | 2 |
| loss | average | 1,872/1,872 | 8/8 | 14.064 | 6.216 | 86.6 | 2.68e-15 | 2 |
| loss | resistive | 1,872/1,872 | 8/8 | 34.013 | 6.678 | 86.8 | 5.29e-15 | 2 |
| loss | installed | 1,872/1,872 | 8/8 | 18.870 | 4.221 | 86.2 | 3.15e-15 | 2 |
| loss | integrated | 1,872/1,872 | 8/8 | 7.908 | 3.868 | 86.7 | 2.9e-15 | 2 |
| mild | ordinary | 1,872/1,872 | 8/8 | 15.022 | 4.235 | 87.3 | 3.81e-15 | 2 |
| mild | average | 1,872/1,872 | 8/8 | 24.796 | 5.623 | 86.7 | 3.08e-15 | 2 |
| mild | resistive | 1,872/1,872 | 8/8 | 15.977 | 3.499 | 86.4 | 4.32e-15 | 2 |
| mild | installed | 1,872/1,872 | 8/8 | 26.897 | 6.028 | 85.6 | 3.45e-15 | 2 |
| mild | integrated | 1,872/1,872 | 8/8 | 11.853 | 4.523 | 87.0 | 3.5e-15 | 2 |
| pole | ordinary | 1,872/1,872 | 8/8 | 14.537 | 3.298 | 87.2 | 8.2e-15 | 2 |
| pole | average | 1,872/1,872 | 8/8 | 7.526 | 3.941 | 86.8 | 1.1e-14 | 2 |
| pole | resistive | 1,872/1,872 | 8/8 | 4.408 | 2.661 | 86.8 | 8.62e-15 | 2 |
| pole | installed | 1,872/1,872 | 8/8 | 43.235 | 4.730 | 86.5 | 9.42e-15 | 2 |
| pole | integrated | 1,872/1,872 | 8/8 | 39.473 | 4.971 | 86.8 | 1.04e-14 | 2 |
| hard | ordinary | 2,256/2,256 | 8/8 | 23.395 | 6.167 | 94.3 | 9.1e-15 | 2 |
| hard | average | 2,256/2,256 | 8/8 | 12.910 | 6.097 | 94.3 | 9.14e-15 | 2 |
| hard | resistive | 2,256/2,256 | 8/8 | 22.917 | 6.057 | 93.3 | 4.47e-15 | 2 |
| hard | installed | 2,304/2,304 | 8/8 | 13.417 | 4.164 | 94.7 | 8.06e-15 | 2 |
| hard | integrated | 2,304/2,304 | 8/8 | 68.800 | 4.530 | 94.7 | 8.14e-15 | 2 |
| opaque | ordinary | 17,280/17,280 | 72/72 | 42.759 | 9.999 | 299.9 | 6.43e-15 | 0 |
| opaque | average | 17,280/17,280 | 72/72 | 59.382 | 11.684 | 299.9 | 6.3e-15 | 0 |
| opaque | resistive | 17,280/17,280 | 72/72 | 50.819 | 10.346 | 300.7 | 5.46e-15 | 0 |
| opaque | installed | 17,280/17,280 | 72/72 | 65.908 | 11.391 | 296.5 | 5.85e-15 | 0 |
| opaque | integrated | 17,280/17,280 | 72/72 | 26.707 | 8.787 | 300.1 | 5.9e-15 | 0 |
| inductive | ordinary | 17,280/17,280 | 72/72 | 23.299 | 9.151 | 300.9 | 1.36e-14 | 2 |
| inductive | average | 17,280/17,280 | 72/72 | 83.600 | 14.857 | 300.7 | 1.31e-14 | 2 |
| inductive | resistive | 17,280/17,280 | 72/72 | 54.982 | 13.468 | 300.5 | 9.49e-15 | 2 |
| inductive | installed | 17,280/17,280 | 72/72 | 63.986 | 12.554 | 294.6 | 1.28e-14 | 2 |
| inductive | integrated | 17,280/17,280 | 72/72 | 42.428 | 12.738 | 300.2 | 1.39e-14 | 2 |
| capacitive | ordinary | 17,280/17,280 | 72/72 | 63.863 | 11.072 | 300.6 | 5.64e-14 | 2 |
| capacitive | average | 17,280/17,280 | 72/72 | 49.250 | 16.144 | 300.1 | 4.61e-14 | 2 |
| capacitive | resistive | 17,280/17,280 | 72/72 | 45.512 | 14.270 | 300.2 | 3.99e-14 | 2 |
| capacitive | installed | 17,280/17,280 | 72/72 | 38.425 | 9.392 | 296.9 | 4.62e-14 | 2 |
| capacitive | integrated | 17,280/17,280 | 72/72 | 38.974 | 11.442 | 300.4 | 4.61e-14 | 2 |
| cube | ordinary | 960 | 8 | 1.007 | 0.599 | 74.8 | 1.76e-15 | 1 |
| cube | average | 960 | 8 | 9.383 | 1.754 | 74.4 | 1.77e-15 | 1 |
| cube | resistive | 960 | 8 | 10.683 | 1.498 | 74.7 | 1.88e-15 | 1 |
| cube | installed | 960 | 8 | 5.939 | 1.810 | 73.8 | 1.67e-15 | 1 |
| cube | integrated | 960 | 8 | 2.250 | 1.056 | 74.8 | 1.76e-15 | 1 |
| cube bi | ordinary | 960 | 8 | 4.233 | 1.092 | 78.8 | 1.32e-15 | 1 |
| cube bi | average | 960 | 8 | 4.259 | 1.689 | 78.6 | 1.55e-15 | 1 |
| cube bi | resistive | 960 | 8 | 3.086 | 1.402 | 78.7 | 1.49e-15 | 1 |
| cube bi | installed | 960 | 8 | 5.583 | 1.426 | 78.5 | 1.58e-15 | 1 |
| cube bi | integrated | 960 | 8 | 1.047 | 0.779 | 79.0 | 1.34e-15 | 1 |
| pair | ordinary | 960/960 | 8/8 | 6.404 | 1.546 | 75.3 | 5.53e-15 | 2 |
| pair | average | 960/960 | 8/8 | 3.401 | 2.133 | 75.0 | 5.49e-15 | 2 |
| pair | resistive | 960/960 | 8/8 | 13.336 | 3.537 | 75.0 | 4.5e-15 | 2 |
| pair | installed | 960/960 | 8/8 | 14.150 | 1.608 | 74.0 | 5.11e-15 | 2 |
| pair | integrated | 960/960 | 8/8 | 20.108 | 2.591 | 74.5 | 4.96e-15 | 2 |
| pair bi | ordinary | 960/960 | 8/8 | 5.929 | 1.899 | 79.0 | 4.08e-15 | 2 |
| pair bi | average | 960/960 | 8/8 | 8.710 | 2.524 | 79.2 | 3.94e-15 | 2 |
| pair bi | resistive | 960/960 | 8/8 | 9.878 | 1.758 | 78.8 | 3.75e-15 | 2 |
| pair bi | installed | 960/960 | 8/8 | 13.768 | 2.835 | 78.2 | 3.76e-15 | 2 |
| pair bi | integrated | 960/960 | 8/8 | 12.747 | 2.279 | 78.9 | 4.05e-15 | 2 |
| tensor | ordinary | 960/960 | 8/8 | 46.933 | 2.842 | 74.6 | 2.92e-15 | 2 |
| tensor | average | 960/960 | 8/8 | 4.745 | 1.801 | 74.7 | 2.98e-15 | 2 |
| tensor | resistive | 960/960 | 8/8 | 9.416 | 2.346 | 75.1 | 3.53e-15 | 2 |
| tensor | installed | 960/960 | 8/8 | 11.043 | 2.095 | 74.4 | 2.98e-15 | 2 |
| tensor | integrated | 960/960 | 8/8 | 12.708 | 1.847 | 74.3 | 2.98e-15 | 2 |
| tensor bi | ordinary | 960/960 | 8/8 | 57.103 | 2.821 | 78.8 | 2.3e-15 | 2 |
| tensor bi | average | 960/960 | 8/8 | 5.603 | 1.924 | 78.5 | 2.21e-15 | 2 |
| tensor bi | resistive | 960/960 | 8/8 | 9.255 | 1.490 | 78.5 | 2.28e-15 | 2 |
| tensor bi | installed | 960/960 | 8/8 | 13.482 | 1.886 | 78.8 | 2.21e-15 | 2 |
| tensor bi | integrated | 960/960 | 8/8 | 7.600 | 2.049 | 78.8 | 2.21e-15 | 2 |
| radial | ordinary | 960/960 | 1/1 | 16.485 | 5.067 | 131.8 | 1.62e-15 | 2 |
| radial | average | 960/960 | 1/1 | 49.476 | 11.499 | 131.8 | 1.63e-15 | 2 |
| radial | resistive | 960/960 | 1/1 | 35.292 | 6.629 | 132.0 | 1.59e-15 | 2 |
| radial | installed | 960/960 | 1/1 | 26.082 | 6.541 | 131.8 | 1.63e-15 | 2 |
| radial | integrated | 960/960 | 1/1 | 27.954 | 6.307 | 131.9 | 1.65e-15 | 2 |
| radial bi | ordinary | 960/960 | 1/1 | 12.130 | 3.925 | 107.6 | 1.76e-15 | 2 |
| radial bi | average | 960/960 | 1/1 | 26.826 | 7.413 | 107.4 | 1.77e-15 | 2 |
| radial bi | resistive | 960/960 | 1/1 | 14.399 | 5.885 | 107.6 | 1.73e-15 | 2 |
| radial bi | installed | 960/960 | 1/1 | 27.402 | 6.214 | 107.5 | 1.77e-15 | 2 |
| radial bi | integrated | 960/960 | 1/1 | 18.070 | 7.005 | 107.7 | 1.77e-15 | 2 |


## Default resolution

| problem | load | duality m | relative | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| null | ordinary | 5.527e-05 | – | – | – | – | – | 3.4281e-05 | – |
| null | average | 2.759e-16 | – | – | – | – | – | 2.4637e-05 | – |
| null | installed | 2.489e-16 | – | – | – | – | – | 2.4637e-05 | – |
| null | integrated | 2.834e-16 | – | – | – | – | – | 2.4637e-05 | – |
| rim | ordinary | 5.527e-05 | 0.3057 | 97.917 | 1.2504 | – | 0/0 | 2.4618e-05 | 0.24334 |
| rim | average | 3.676e-16 | 2.156e-12 | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| rim | installed | 3.864e-16 | 2.267e-12 | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| rim | integrated | 3.842e-16 | 2.254e-12 | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| slant | ordinary | 5.527e-05 | 0.2087 | 97.222 | 1.0795 | – | 0/0 | 2.463e-05 | 0.13238 |
| slant | average | 3.788e-16 | 1.583e-12 | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| slant | installed | 3.794e-16 | 1.586e-12 | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| slant | integrated | 3.485e-16 | 1.457e-12 | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| hard | ordinary | 0.0007691 | 0.02849 | 0.000 | 2.0764 | – | 0/0 | 0.00032098 | 0.22242 |
| hard | average | 3.336e-16 | 1.25e-14 | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |
| hard | installed | 2.922e-16 | 1.095e-14 | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |
| hard | integrated | 4.268e-16 | 1.599e-14 | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |

Exchange the physical control to check every sample from the second solve. In the angle list these samples have an inverse suffix.

| inverse problem | load | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|
| rim | ordinary | 90.972 | 1.4853 | – | 0/0 | 2.4641e-05 | 0.19879 |
| rim | average | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| rim | installed | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| rim | integrated | 100.000 | 0.99286 | – | 0/0 | 2.4637e-05 | 0.15738 |
| slant | ordinary | 86.806 | 1.429 | – | 0/0 | 2.4628e-05 | 0.16785 |
| slant | average | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| slant | installed | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| slant | integrated | 100.000 | 0.38614 | – | 0/0 | 2.4636e-05 | 0.10534 |
| hard | ordinary | 0.000 | 1.8419 | – | 0/0 | 0.00031627 | 0.20632 |
| hard | average | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |
| hard | installed | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |
| hard | integrated | 0.000 | 1.9544 | – | 0/0 | 0.00031859 | 0.21376 |

| problem | load | currents | sectors | wall s | CPU s | peak MiB | residual | alerts |
|---|---|---|---|---:|---:|---:|---:|---:|
| null | ordinary | 5,616 | 8 | 6.910 | 3.806 | 202.4 | 1.86e-15 | 1 |
| null | average | 5,616 | 8 | 9.309 | 4.361 | 203.2 | 2.23e-15 | 1 |
| null | installed | 5,616 | 8 | 12.821 | 4.115 | 198.6 | 2.17e-15 | 1 |
| null | integrated | 5,616 | 8 | 31.513 | 7.261 | 199.3 | 2e-15 | 1 |
| rim | ordinary | 5,616/5,616 | 8/8 | 24.785 | 8.787 | 205.8 | 2e-15 | 2 |
| rim | average | 5,616/5,616 | 8/8 | 30.824 | 9.286 | 206.7 | 2.15e-15 | 2 |
| rim | installed | 5,616/5,616 | 8/8 | 20.306 | 10.570 | 204.1 | 2.2e-15 | 2 |
| rim | integrated | 5,616/5,616 | 8/8 | 166.924 | 13.932 | 205.1 | 2.05e-15 | 2 |
| slant | ordinary | 5,616/5,616 | 8/8 | 20.782 | 8.095 | 206.1 | 2.03e-15 | 2 |
| slant | average | 5,616/5,616 | 8/8 | 39.398 | 10.209 | 206.7 | 2.23e-15 | 2 |
| slant | installed | 5,616/5,616 | 8/8 | 60.532 | 12.164 | 203.7 | 2.24e-15 | 2 |
| slant | integrated | 5,616/5,616 | 8/8 | 58.126 | 15.814 | 207.4 | 2.11e-15 | 2 |
| hard | ordinary | 5,616/5,616 | 8/8 | 30.860 | 10.122 | 206.2 | 1.7e-14 | 2 |
| hard | average | 5,616/5,616 | 8/8 | 37.534 | 13.884 | 206.9 | 2e-14 | 2 |
| hard | installed | 5,616/5,616 | 8/8 | 52.691 | 10.099 | 203.3 | 1.85e-14 | 2 |
| hard | integrated | 5,616/5,616 | 8/8 | 38.553 | 10.745 | 205.9 | 2.01e-14 | 2 |


## Fine resolution

| problem | load | duality m | relative | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| null | ordinary | 1.251e-05 | – | – | – | – | – | 2.5944e-05 | – |
| null | average | 6.127e-16 | – | – | – | – | – | 2.0895e-05 | – |
| rim | ordinary | 1.251e-05 | 0.07515 | 100.000 | 0.53148 | – | 0/0 | 1.5035e-05 | 0.18922 |
| rim | average | 7.469e-16 | 4.577e-12 | 100.000 | 0.40539 | – | 0/0 | 1.5036e-05 | 0.15783 |
| slant | ordinary | 1.251e-05 | 0.04889 | 100.000 | 0.78115 | – | 0/0 | 1.5033e-05 | 0.094682 |
| slant | average | 8.204e-16 | 3.263e-12 | 100.000 | 0.84828 | – | 0/0 | 1.5034e-05 | 0.10991 |

Exchange the physical control to check every sample from the second solve. In the angle list these samples have an inverse suffix.

| inverse problem | load | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|
| rim | ordinary | 100.000 | 0.52275 | – | 0/0 | 1.5037e-05 | 0.14444 |
| rim | average | 100.000 | 0.40539 | – | 0/0 | 1.5036e-05 | 0.15783 |
| slant | ordinary | 98.611 | 1.0244 | – | 0/0 | 1.5034e-05 | 0.13189 |
| slant | average | 100.000 | 0.84828 | – | 0/0 | 1.5034e-05 | 0.10991 |

| problem | load | currents | sectors | wall s | CPU s | peak MiB | residual | alerts |
|---|---|---|---|---:|---:|---:|---:|---:|
| null | ordinary | 16,440 | 8 | 193.574 | 52.189 | 733.6 | 4.75e-15 | 1 |
| null | average | 16,440 | 8 | 232.868 | 54.145 | 733.8 | 3.45e-15 | 1 |
| rim | ordinary | 16,440/16,440 | 8/8 | 531.363 | 132.818 | 758.4 | 4.23e-15 | 2 |
| rim | average | 16,440/16,440 | 8/8 | 491.800 | 108.410 | 758.6 | 3.55e-15 | 2 |
| slant | ordinary | 16,440/16,440 | 8/8 | 443.379 | 116.929 | 758.4 | 4.02e-15 | 2 |
| slant | average | 16,440/16,440 | 8/8 | 432.905 | 111.075 | 758.4 | 3.6e-15 | 2 |

## Check the public option against the integrated load

Installed uses `dual_wall=true` with the native scalar kernel for uniform scalar inputs. For the spatial and directional boxes it uses the production tensor path. Integrated requests exactly the same option, giving each scalar as a diagonal matrix. Average is the original tensor experiment, which included the tangent frame products on all inputs.

The intended spacing was identical on the reduced hard case. A minute change after the tangent dot products changed the grid. Preserve an exactly isotropic input during projection. Check both wall values. The table uses planning only to recover the two requested edge lengths in meters.

| mode | original | inverse | currents |
|---|---:|---:|---:|
| average | 0.021841031633270076 | 0.021841031633270079 | 2256/2256 |
| installed | 0.021841031633270086 | 0.021841031633270086 | 2304/2304 |
| integrated | 0.021841031633270086 | 0.021841031633270086 | 2304/2304 |

Compare installed to each other implementation below. Equal sizes count the unknowns and symmetry sectors for both solves. The relative column is the larger of the original and inverse peak-normalized changes across all channels. Require the integrated result to agree within 1e−13 m plus 1e−10 of peak even for nearly matched walls.

* Largest change against average was 0.003611 m.
* Largest change against integrated was 3.2865e-16 m.

| level | case | reference | equal sizes | original m | inverse m | relative |
|---|---|---|---|---:|---:|---:|
| standard | null | average | yes | 4.545e-17 | – | 3.707e-13 |
| standard | null | integrated | yes | 6.256e-17 | – | 5.103e-13 |
| standard | rim | average | yes | 7.794e-17 | 6.061e-17 | 3.155e-13 |
| standard | rim | integrated | yes | 7.612e-17 | 7.575e-17 | 3.081e-13 |
| standard | hard | average | no | 0.003611 | 0.003611 | 0.1152 |
| standard | hard | integrated | yes | 2.023e-16 | 2.085e-16 | 6.829e-15 |
| standard | tensor | average | yes | 0 | 0 | 0 |
| standard | tensor | integrated | yes | 0 | 0 | 0 |
| standard | tensor bi | average | yes | 0 | 0 | 0 |
| standard | tensor bi | integrated | yes | 0 | 0 | 0 |
| standard | capacitive | average | yes | 2.474e-16 | 4.539e-16 | 5.961e-15 |
| standard | capacitive | integrated | yes | 2.987e-16 | 3.286e-16 | 4.317e-15 |
| standard | slant | average | yes | 6.296e-17 | 7.597e-17 | 2.66e-13 |
| standard | slant | integrated | yes | 6.058e-17 | 6.296e-17 | 2.205e-13 |
| standard | inductive | average | yes | 2.378e-16 | 2.384e-16 | 2.822e-15 |
| standard | inductive | integrated | yes | 2.792e-16 | 2.109e-16 | 3.305e-15 |
| standard | cube | average | yes | 2.757e-17 | – | 3.257e-15 |
| standard | cube | integrated | yes | 3.213e-17 | – | 3.796e-15 |
| standard | cube bi | average | yes | 2.438e-17 | – | 6.56e-16 |
| standard | cube bi | integrated | yes | 2.777e-17 | – | 7.47e-16 |
| standard | pair | average | yes | 7.927e-17 | 6.331e-17 | 1.713e-15 |
| standard | pair | integrated | yes | 8.01e-17 | 5.573e-17 | 1.731e-15 |
| standard | pair bi | average | yes | 7.682e-17 | 4.178e-17 | 1.584e-15 |
| standard | pair bi | integrated | yes | 7.635e-17 | 4.113e-17 | 1.574e-15 |
| standard | radial | average | yes | 0 | 0 | 0 |
| standard | radial | integrated | yes | 1.876e-17 | 2.262e-17 | 1.266e-15 |
| standard | radial bi | average | yes | 0 | 0 | 0 |
| standard | radial bi | integrated | yes | 1.412e-17 | 1.552e-17 | 4.053e-16 |
| standard | loss | average | yes | 7.729e-17 | 1.077e-16 | 4.894e-15 |
| standard | loss | integrated | yes | 7.36e-17 | 9.155e-17 | 4.159e-15 |
| standard | mild | average | yes | 1.04e-16 | 1.321e-16 | 3.834e-15 |
| standard | mild | integrated | yes | 1.078e-16 | 1.347e-16 | 3.909e-15 |
| standard | pole | average | yes | 2.238e-16 | 1.963e-16 | 2.473e-15 |
| standard | pole | integrated | yes | 2.222e-16 | 1.735e-16 | 2.455e-15 |
| standard | opaque | average | yes | 1.039e-16 | 1.044e-16 | 2.054e-15 |
| standard | opaque | integrated | yes | 1.117e-16 | 7.664e-17 | 2.197e-15 |
| stock | rim | average | yes | 6.472e-17 | 6.118e-17 | 3.797e-13 |
| stock | rim | integrated | yes | 6.564e-17 | 7.728e-17 | 4.533e-13 |
| stock | slant | average | yes | 6.296e-17 | 5.918e-17 | 2.632e-13 |
| stock | slant | integrated | yes | 7.661e-17 | 7.708e-17 | 3.222e-13 |
| stock | null | average | yes | 5.45e-17 | – | 2.212e-12 |
| stock | null | integrated | yes | 6.247e-17 | – | 2.535e-12 |
| stock | hard | average | yes | 2.15e-16 | 1.986e-16 | 8.059e-15 |
| stock | hard | integrated | yes | 1.805e-16 | 2.541e-16 | 9.523e-15 |

## Reproduce from the tool directory

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch
for n in opaque inductive capacitive; do
  python -m checks.ghost_compare "$n" --prepare || exit
done
(
  nice -n 19 python -m checks.wall_duality null ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality rim ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality hard ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor ordinary --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality capacitive ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality slant ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality inductive ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality cube ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality cube ordinary --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality pair ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality pair ordinary --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality radial ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality radial ordinary --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality loss ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality mild ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality pole ordinary --level standard || exit
  nice -n 19 python -m checks.wall_duality opaque ordinary --level standard || exit
) >results/wall_test_ordinary.jsonl
(
  nice -n 19 python -m checks.wall_duality null average --level standard || exit
  nice -n 19 python -m checks.wall_duality rim average --level standard || exit
  nice -n 19 python -m checks.wall_duality hard average --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor average --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor average --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality capacitive average --level standard || exit
  nice -n 19 python -m checks.wall_duality slant average --level standard || exit
  nice -n 19 python -m checks.wall_duality inductive average --level standard || exit
  nice -n 19 python -m checks.wall_duality cube average --level standard || exit
  nice -n 19 python -m checks.wall_duality cube average --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality pair average --level standard || exit
  nice -n 19 python -m checks.wall_duality pair average --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality radial average --level standard || exit
  nice -n 19 python -m checks.wall_duality radial average --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality loss average --level standard || exit
  nice -n 19 python -m checks.wall_duality mild average --level standard || exit
  nice -n 19 python -m checks.wall_duality pole average --level standard || exit
  nice -n 19 python -m checks.wall_duality opaque average --level standard || exit
) >results/wall_test_average.jsonl
(
  nice -n 19 python -m checks.wall_duality null resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality rim resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality hard resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor resistive --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality capacitive resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality slant resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality inductive resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality cube resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality cube resistive --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality pair resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality pair resistive --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality radial resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality radial resistive --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality loss resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality mild resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality pole resistive --level standard || exit
  nice -n 19 python -m checks.wall_duality opaque resistive --level standard || exit
) >results/wall_test_resistive.jsonl
(
  nice -n 19 python -m checks.wall_duality rim ordinary --level stock || exit
  nice -n 19 python -m checks.wall_duality slant ordinary --level stock || exit
  nice -n 19 python -m checks.wall_duality null ordinary --level stock || exit
  nice -n 19 python -m checks.wall_duality hard ordinary --level stock || exit
) >results/wall_test_ordinary_stock.jsonl
(
  nice -n 19 python -m checks.wall_duality rim average --level stock || exit
  nice -n 19 python -m checks.wall_duality slant average --level stock || exit
  nice -n 19 python -m checks.wall_duality null average --level stock || exit
  nice -n 19 python -m checks.wall_duality hard average --level stock || exit
) >results/wall_test_average_stock.jsonl
(
  nice -n 19 python -m checks.wall_duality rim ordinary --level fine || exit
  nice -n 19 python -m checks.wall_duality slant ordinary --level fine || exit
  nice -n 19 python -m checks.wall_duality null ordinary --level fine || exit
) >results/wall_test_ordinary_fine.jsonl
(
  nice -n 19 python -m checks.wall_duality rim average --level fine || exit
  nice -n 19 python -m checks.wall_duality slant average --level fine || exit
  nice -n 19 python -m checks.wall_duality null average --level fine || exit
) >results/wall_test_average_fine.jsonl
(
  nice -n 19 python -m checks.wall_duality null installed --level standard || exit
  nice -n 19 python -m checks.wall_duality rim installed --level standard || exit
  nice -n 19 python -m checks.wall_duality hard installed --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor installed --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor installed --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality capacitive installed --level standard || exit
  nice -n 19 python -m checks.wall_duality slant installed --level standard || exit
  nice -n 19 python -m checks.wall_duality inductive installed --level standard || exit
  nice -n 19 python -m checks.wall_duality cube installed --level standard || exit
  nice -n 19 python -m checks.wall_duality cube installed --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality pair installed --level standard || exit
  nice -n 19 python -m checks.wall_duality pair installed --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality radial installed --level standard || exit
  nice -n 19 python -m checks.wall_duality radial installed --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality loss installed --level standard || exit
  nice -n 19 python -m checks.wall_duality mild installed --level standard || exit
  nice -n 19 python -m checks.wall_duality pole installed --level standard || exit
  nice -n 19 python -m checks.wall_duality opaque installed --level standard || exit
) >results/wall_test_installed.jsonl
(
  nice -n 19 python -m checks.wall_duality rim installed --level stock || exit
  nice -n 19 python -m checks.wall_duality slant installed --level stock || exit
  nice -n 19 python -m checks.wall_duality null installed --level stock || exit
  nice -n 19 python -m checks.wall_duality hard installed --level stock || exit
) >results/wall_test_installed_stock.jsonl
(
  nice -n 19 python -m checks.wall_duality hard integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality pole integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality mild integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality loss integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality rim integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality slant integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality null integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality tensor integrated --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality capacitive integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality inductive integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality cube integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality cube integrated --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality pair integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality pair integrated --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality radial integrated --level standard || exit
  nice -n 19 python -m checks.wall_duality radial integrated --level standard --bi || exit
  nice -n 19 python -m checks.wall_duality opaque integrated --level standard || exit
) >results/wall_test_integrated.jsonl
(
  nice -n 19 python -m checks.wall_duality hard integrated --level stock || exit
  nice -n 19 python -m checks.wall_duality rim integrated --level stock || exit
  nice -n 19 python -m checks.wall_duality slant integrated --level stock || exit
  nice -n 19 python -m checks.wall_duality null integrated --level stock || exit
) >results/wall_test_integrated_stock.jsonl
python -m checks.wall_duality_report --collect results/wall_test_ordinary.jsonl results/wall_test_average.jsonl results/wall_test_resistive.jsonl results/wall_test_ordinary_stock.jsonl results/wall_test_average_stock.jsonl results/wall_test_ordinary_fine.jsonl results/wall_test_average_fine.jsonl results/wall_test_installed.jsonl results/wall_test_installed_stock.jsonl results/wall_test_integrated.jsonl results/wall_test_integrated_stock.jsonl
```
