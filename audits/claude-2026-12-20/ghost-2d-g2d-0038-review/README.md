# G2D-0038 independent review: high-contrast mesh error, core sign, P1 against P2

Reviewed evidence: `db344abf2a55386959ae58f6facee55d0ae67ffd` (hashes verified). Product baseline `9031e3af`, unmodified export; the sign change exists only inside disposable research processes. Research only.

Disposition: **approved as a research record**. The decision to retain the current solver and every gate is supported. The main physical claims survive an independent method. Several limits and two additions are listed below.

## My method

I wrote a separate reference solver (`scripts/mfs.py`) that shares no code with the product or with the cloud reference. It uses the method of fundamental solutions: point sources placed off the analytic interfaces and a least-squares fit of the interface conditions. It has no boundary integrals and no singular quadrature, and it reports a boundary residual. I also wrote my own cylinder series and my own generator for the product input.

## Results

| Question | What I found |
|---|---|
| Is the cloud smooth-body reference right? | Yes. My solver matches the published skew2 reference to 8.0e-13 (VV) and 2.4e-14 (HH), and the lobed case to 1e-14, with no fitted factor. Boundary residual 1.7e-13. My series matches both published cylinder arrays to 8e-15. |
| Do the dense table values reproduce? | Yes, all seven rows, with my own geometry code and reference: 17.19% / 0.482%, 17.18% / 0.682%, 1.783% / 0.149%, 0.221% / 0.132%, 4.21% / 0.133% (condition gate fails), 0.0204% / 0.0167%, 0.0947% / 0.000388%. |
| Inner or outer boundary? | Inner. Resampling only the inner curve gives 4.21%; only the outer leaves 17.22%. Bisecting chords without moving the outline leaves 17.22%. |
| Same conclusion without any polygon solve? | Yes. A smooth body whose core is shrunk to the polygon's area (ratio 0.999916) moves my reference by 19.5%, and the product polygon result then agrees with it to 3.2% (2.3% for the 656 collinear mesh). Shrinking only the outer curve moves the reference by 0.057%. |
| Is there a narrow VV response at 1479.85 MHz? | Yes. A pole fit to my own 41-frequency scan gives 1479.850273 MHz, imaginary part 0.51605 MHz, Q 1,434, held-out error 7.7e-6 against 4.9e-2 for a polynomial. The polygon run best matches the smooth response 50 kHz lower. The area deficit predicts 62 kHz. |
| Near-frequency controls | At 1.45, 1.4785 and 1.52 GHz the original VV error is 1.5–3.9% instead of 17%, and the geometry offset brings it to 0.15–0.48%. |
| Core sign and conditioning | Reversing the core sign lowered the condition estimate in every case I ran: 8 cylinder material sets with an exact series (lossless 17, 400; lossy 400−40i, 4−4i, 1600−i; negative −2−0.1i; small 2; magnetic lossy) and 6 skew settings. Ratios 1.3 to 42. Cylinder errors changed by under 4%. I found no failing case. |
| Core sign on the shell | Reversing only the shell is harmful: condition 1.71e6, gate fails. |
| P1 against P2 at εᵣ=800, 5,248 unknowns | Reproduced: P1 × 1,312 gives 3.71e-6 / 5.09e-3, P2 × 656 gives 1.91e-5 / 8.34e-6. |

## Additions and counterexamples

1. **There are more narrow modes, including in HH.** My scan shows an HH pole near 1482.50 MHz (Q about 910). At 1.4815 GHz the original HH error is 1.89%, and it is still 0.54% after both changes. A single pole does not fit a 20 MHz window in either channel. The skew2 case is not a one-resonance problem.
2. **The P1/P2 pattern is by channel, not by case.** In five equal-size comparisons P1 was better in VV every time and P2 was better in HH every time. P2 had the smaller worst-channel error in four of five (factors 8 to 267); the exception is εᵣ=400 at 1.48 GHz, where the VV resonance dominates.
3. **Without the sign change the large εᵣ=800 runs fail the condition gate** (3.6e6 and 6.0e6). The P1/P2 comparison there cannot be made on the present formulation within the gates.
4. **The combination is not always better than the geometry offset alone.** On an unseen setting (εᵣ=250, 1.31 GHz) HH is 4.67% original, 0.71% with the offset, 0.84% with both.
5. **Nonuniform samples.** With samples bunched along the same curves the original VV error grows to 21.9% and 29.7%. The offset still helps (3.0% and 5.4%; 0.44% and 0.81% with the sign), but the gain shrinks as spacing becomes less even.
6. **Forced hierarchical fit on unseen high-contrast cases.** With the stock fit and three fit seeds each, fields differ from the same-mesh dense solve by up to 6.1e-8 with the gate passing; 322 to 704 of 722 columns exceed 1e-10. These systems have 1,312 and 2,624 unknowns, where the automatic solver would use dense LU.

## On uniqueness of the reversed sign

On a disk, the present orientation produces interior modes with the factor H − iH′, which shrinks like 1/(2ka) for low orders (0.017 at ka = 30). The reversed sign gives H + iH′, which stays between 1.2 and 3.3 times H. I found no exact zero of either factor for passive media. An energy argument for the exterior Robin problem suggests the reversed sign is the one with guaranteed uniqueness for a bounded region with passive material. This rests on my reading of the kernel and normal conventions, which I confirmed only through the conditioning behaviour. It is not a proof for the product code.

## Limits of this review

- No reference for the literal polygon. That the polygon answer is itself converged rests on the product's own P2/P3 agreement.
- No narrow-gap, corner or contact case. My reference needs smooth, separated curves.
- No dispersive media, no bodies with more than one inclusion, no open arcs.
- The grouped-weight fit (pair38) and the test24 seed study were not rerun. I ran only the stock fit on my own cases.
- The modal sign analysis is for a disk. The root search was numerical and bounded (orders 0–40, |z| up to about 70).
- Timings in my tables shared the machine and are not benchmarks. Linux only.

## Files

`scripts/` solver, driver, job lists and analysis. `results/an1.txt` is the full table of 91 product runs against my reference; `results/runs/` holds one JSON per run. Arrays are not committed.
