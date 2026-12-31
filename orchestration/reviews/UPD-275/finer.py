"""finer.py CHECKOUT FOLDER CASE SKIN GHZ[;GHZ...] [fine=1;1.5;2;3] [codex=FOLDER]: does a coated body settle with finer triangles?

As coated_round.py, with GRIM's triangles made finer by these factors (its own side is divided by them), against GHOST; and,
with codex, by Codex's solver on GRIM's own triangles, which has other equations for the same body (levels only).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import coated_round as c


def main():
    import numpy as np
    from bodies import AZ, EL
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    case, skin = sys.argv[3], sys.argv[4]
    ghz = [float(g) for g in sys.argv[5].split(";")]
    body, _, part = case.partition("/")
    line, _frequencies, parts = c.BODIES[body]
    one, _, other = skin.partition("|")
    other = other or "metal"
    on = parts[part] if part else range(len(line) - 1)
    skins = [1 if i in on else 2 for i in range(len(line) - 1)]
    table = np.array([[0.0] * len(ghz), [c.ohms(one, g) / c.ETA0 for g in ghz], [c.ohms(other, g) / c.ETA0 for g in ghz]])
    known = c.ghost(line, [0 if other == "metal" and s == 2 else s for s in skins], ghz, AZ, EL, table)
    triangles, number = c.turned_in_parts(line, skins)
    grid = np.stack([np.cos(np.radians(EL)) * np.cos(np.radians(AZ)), np.cos(np.radians(EL)) * np.sin(np.radians(AZ)), np.sin(np.radians(EL))], 1)
    shape = MeshShape(to_axis_frame(triangles), skin=number)
    frame = to_axis_frame(np.eye(3))
    towards = grid @ frame
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(towards)])
    up = np.stack([-np.sin(np.radians(EL)) * np.cos(np.radians(AZ)), -np.sin(np.radians(EL)) * np.sin(np.radians(AZ)), np.cos(np.radians(EL))], 1)
    flat = np.stack([-np.sin(np.radians(AZ)), np.cos(np.radians(AZ)), 0 * AZ], 1)
    turn = np.einsum("aix,bix->iab", own, np.stack([up, flat]))
    for f, g in enumerate(ghz):
        wave = c.C0 / g / 1e9
        skin_ = fw.skin_of(shape)
        size = fw.Size.of(shape, 1.0 if other != "metal" else float(np.isin(number, 1) @ shape.area / shape.area.sum()))
        usual = size.side(g, float(fw.finer_for(table[:, f:f + 1], 1)[0]))
        for fine in map(float, c.option.get("fine", "1;1.5;2;3").split(";")):
            mesh = fw.even(skin_, usual / fine)
            system = fw.System(mesh, g, fw.threads_here(), table[:, f])
            count = system.size
            system.fill()
            system.factor()
            got = system.fields(towards)
            field = np.einsum("iac,icd,ibd->iab", turn, got[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn)[:, [0, 1], [0, 1]]
            say(f"{case} {skin} {g:g} GHz, sides {usual / fine / wave:.3f} wavelengths, {count:,} unknowns, GRIM - GHOST", field, known[:, f])
            if "codex" in c.option and fine == float(c.option.get("at", 1)):
                sys.path.insert(0, c.option["codex"])
                import check
                own_t = mesh.triangles @ frame.T / wave
                m = check.Mesh(own_t).operators().incident(AZ, EL)
                z = np.conj(table[mesh.coat, f])
                sigma = m.solve(z, 0)
                level = check.db(sigma * wave ** 2).reshape(-1, 2)[:, ::-1]
                off = level - c.db(known[:, f])
                print("   Codex's solver on the same triangles - GHOST: within 3 dB "
                      f"{100 * np.mean(np.abs(off) < 3):.1f}%, most {np.abs(off).max():.1f}; GRIM - Codex: within 1 dB {100 * np.mean(np.abs(c.db(field) - level) < 1):.1f}%, "
                      f"3 dB {100 * np.mean(np.abs(c.db(field) - level) < 3):.1f}%", flush=True)


def say(words, mine, right):
    import numpy as np
    text = []
    for p, label in enumerate(("VV", "HH")):
        off, level = c.db(mine[:, p]) - c.db(right[:, p]), c.db(right[:, p])
        near = level > level.max() - 20
        text.append(f"{label} 1 dB {100 * np.mean(np.abs(off) < 1):5.1f}% 3 dB {100 * np.mean(np.abs(off) < 3):5.1f}% most {np.abs(off).max():5.2f}, within 20 dB of the peak {np.abs(off[near]).max():.2f}, peak {level.max():.1f}")
    print(f"{words}: off {100 * np.sqrt(np.mean(np.abs(mine - right) ** 2) / np.mean(np.abs(right) ** 2)):.1f}% | " + " | ".join(text), flush=True)


if __name__ == "__main__":
    main()
