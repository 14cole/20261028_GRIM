"""resonance.py TREE CODEX_FOLDER BOARD ball|NAME [GHZ]: Codex's solver on false resonances.

ball         a metal ball of 0.1 m (first false resonance at 1.3091 GHz, shifted a little by the mesh), 41 frequencies, with
             the solver's share of the magnetic equation and with none, against the exact series. The mesh is the same throughout.
NAME GHZ     a vehicle drawing at seven frequencies 0.15 MHz apart around GHZ: how far each look is from the line through the others
"""
import os, sys
sys.argv, args = ["both.py", *sys.argv[1:4], "none"], sys.argv[4:]
import pathlib, runpy
import numpy as np
m = runpy.run_path(str(pathlib.Path(__file__).parent / "both.py"), run_name="m")
level, tree, codex, board = m["level"], *sys.argv[1:4]
inside = lambda d: d["interior"]["max_field"]
if args[0] == "ball":
    from bodies import ball_mesh, ball_field
    t, ghz = ball_mesh(.1, 3), np.linspace(1.300, 1.330, 41)
    for share in (0., .01, .03):
        f, d = m["by_codex"](t, ghz, [0., 40., 90.], [0., 20.], options=dict(share=share, spacing=.11, symmetry=False))
        off = np.abs(level(f[..., :2]) - level(np.array([ball_field(.1, g) for g in ghz]))[None, None, :, None])
        at = off.max((0, 1, 3))
        print(f"ball, share {share}: most {at.max():.2f} dB at {ghz[at.argmax()]:.4f} GHz, in the middle {np.median(at):.2f} dB; field inside most "
              f"{max(map(inside, d)):.3f}, middle {np.median(list(map(inside, d))):.3f} of the incoming wave", flush=True)
else:
    name, g = args[0], float(args[1])
    t = np.load(f"{board}/orchestration/reviews/accuracy_goal/drawings/cad_{name}.npy")[:, :, [1, 2, 0]]
    ghz = g + 1.5e-4 * np.arange(-3, 4)
    f, d = m["by_codex"](t, ghz, np.arange(-90., 91., 2.), np.arange(0., 31., 10.))
    f = f[..., :2].transpose(2, 0, 1, 3).reshape(7, -1)
    worst = []
    for i in range(7):
        rest = [j for j in range(7) if j != i]
        line = np.vander(np.arange(7.) - 3, 2)
        c = np.linalg.lstsq(line[rest], f[rest], rcond=None)[0]
        a, b = level(f[i]), level(line[i] @ c)
        up = b >= -40
        worst.append(np.abs(a - b)[up].max())
    print(f"{name} {g} GHz: each of 7 frequencies against the others, looks above -40 dBsm: most " + " ".join(f"{w:.2f}" for w in worst)
          + " dB; field inside " + " ".join(f"{inside(x):.3f}" for x in d), flush=True)
