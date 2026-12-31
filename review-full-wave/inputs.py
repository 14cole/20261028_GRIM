"""Write closed test meshes in inches for the future window run. Nose is +x."""

from A2 import names
from shapes import build, Mesh, sphere, np, c0
from pathlib import Path
import struct


def export(folder, name, t):
    m = Mesh(t)
    assert len(m.v) - m.n + len(t) == 2
    vol = np.einsum("ij,ij", np.cross(t[:, 0], t[:, 1]), t[:, 2]) / 6
    assert vol > 0
    row = np.dtype([("normal", "<3f4"), ("triangle", "<f4", (3, 3)), ("attr", "<u2")])
    records = np.zeros(len(t), row)
    records["normal"] = m.normal
    records["triangle"] = t
    f = folder / (name + ".stl")
    f.write_bytes(
        struct.pack("<80sI", b"Codex solver test, inches, +x nose", len(t))
        + records.tobytes()
    )
    read = np.fromfile(f, dtype=row, offset=84)["triangle"].astype(float)
    check = Mesh(read)
    assert check.n == m.n and np.min(check.area) > 0
    print(
        name, len(t), "faces", vol, "cubic inches", np.ptp(read.reshape(-1, 3), axis=0)
    )


if __name__ == "__main__":
    folder = Path("scratch/window")
    folder.mkdir(parents=True, exist_ok=True)
    export(folder, "sphere", sphere(0.44, 4) * c0 / 1.5e9 / 0.0254)
    for name, fr in names.items():
        t = build(name, fr, 0.3) * c0 / fr / 1e9 / 0.0254
        if name == "rocket":
            a = np.radians(12)
            t = t @ np.array(
                [[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]
            )
        export(folder, name, t)
