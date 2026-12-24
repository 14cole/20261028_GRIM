# Review of the FMM study's `direct` version

A study, not a submission for `main`. The owner decides whether it goes further. Their criterion of 2026-12-24: the FMM becomes the method of choice if it is **both faster and leaner in memory**.

**Result: on large bodies it is both, and I found no wrong field.** On bodies below about 4,500 unknowns nothing changes, because GHOST's Dense solver stays the choice there. Reviewed: `ee910751`, and `fd109791` for the Automatic mode, cards and varying impedances. All bodies are my own; none comes from the study.

## Time and memory in the app's default mode

`speed.py CHECKOUT BODY 4 SCALE automatic`: one frequency, 361 angles, both polarizations, 4 threads, every solve in a process of its own. "Today" is GHOST as in `main`, which chooses between Dense and Compressed by itself.

| Body, at 10 GHz | Unknowns | Today | With the FMM | Time | Memory |
|---|---|---|---|---|---|
| Metal plate with 120 teeth, 3.6 m | 8,382 | 70 s, 3.7 GiB | 40 s, 0.7 GiB | **1.7 times as fast** | **0.20** |
| Open duct, 3.6 m deep | 7,812 | 49 s, 3.3 GiB | 35 s, 1.0 GiB | **1.4 times** | **0.32** |
| Coated wing section, 1.8 m | 10,968 | 567 s, 3.1 GiB | 120 s, 1.9 GiB | **4.7 times** | **0.61** |
| Radome of 0.7 m with a metal plate inside | 6,168 | 31 s, 1.5 GiB | 33 s, 0.8 GiB | 0.9 times | 0.52 |
| Open duct, 1.8 m deep | 4,104 | 16 s, 1.1 GiB | the same, Dense is chosen | 1.0 | 1.0 |

On a Windows runner, with bodies three quarters as large: teeth 1.4 times as fast with 0.26 of the memory, duct 1.2 times with 0.32, coated wing 2.4 times with 0.31.

With a fixed mesh of linear elements against Compressed (`speed.py` without `automatic`, version `ee910751`): 0.7 times as fast at 2,920 unknowns, 1.2 times at 5,320, 4.0 times at 12,418. There the crossover lies near 4,500 unknowns as well.

## The three questions of the request

1. **Can a wrong field pass?** None did. `other_bodies.py` solves the same mesh with Dense: 84 bodies on Windows with `fd109791`, 70 on Windows and 24 on Linux with `ee910751`. Among them are gaps of 1e-4 wavelengths, thin shells, nested and magnetic bodies, water, salt water, a body 10,000 wavelengths from the origin, films, cards and
   sides with varying impedances. The largest difference is 1.8e-11 of the peak, the median 3e-14. A mistake that both evaluations of the near field share would show here, because Dense uses GHOST's own coefficients.
2. **Does it always end in a result or a clear message, within the memory limit?** Yes. `little_memory.py` runs two bodies with limits from 100 MiB to 2 GiB. Each run ended in a result or in GHOST's message about the budget, and no run grew past its limit. A radome of 1 m gets a result with the FMM and none today, because the two estimates of its condition number lie on different sides of GHOST's limit.
3. **Do time and memory hold on other bodies?** Yes, see above.

## Open points

- **The fields of the large coated wing differ by 1.6e-8 of the peak** from today's, on Linux and on Windows. That is far below anything that matters, but more than the study states (2e-10 at most). The FMM is probably not the cause: on a small wing it leaves a residual of 5e-13, GHOST's Dense solver 4.5e-12, and the fields differ by 7e-11.
- **GHOST's condition limit stops large bodies before their size does**, with and without the FMM: a radome with a metal plate inside is refused from about 1 m at 10 GHz (see [large radomes](../large_radomes/README.md)). The FMM's gain lies in this range.
- **Compiled libraries.** The study builds its own with a compiler. Without one GHOST's Compressed takes over. For `main`, prebuilt Windows and Linux libraries would have to be shipped, which is the owner's decision.
